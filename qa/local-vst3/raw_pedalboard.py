"""Version-pinned QA adapter: skip eager Python range inference, not native VST3 checks.

Pedalboard 0.9.23 guesses text ranges for every parameter (1001 or more calls each).
Use native normalized values, with index AND expected name, in a disposable subprocess.
No persistent patch, no plugin changes, and no silent support for other versions.
"""
from contextlib import contextmanager
import math

@contextmanager
def raw_construction(pedalboard):
    if pedalboard.__version__ != '0.9.23':
        raise RuntimeError('Raw adapter verified only for Pedalboard 0.9.23; revalidate version first')
    from pedalboard._pedalboard import _PythonExternalPluginMixin
    original = _PythonExternalPluginMixin.__set_initial_parameter_values__
    def normalized_only(self, values):
        if values:
            raise ValueError('Use explicit normalized parameter fixture after loading')
    _PythonExternalPluginMixin.__set_initial_parameter_values__ = normalized_only
    try:
        yield
    finally:
        _PythonExternalPluginMixin.__set_initial_parameter_values__ = original

def snapshot(plugin):
    # Preserve duplicate display names; no name-keyed map or ambiguous lookup.
    result = [(i, p.name, float(p.raw_value)) for i,p in enumerate(plugin._parameters)]
    if not result or any(not math.isfinite(v) or not 0 <= v <= 1 for _,_,v in result):
        raise RuntimeError('Invalid parameter values')
    return result

def apply_fixture(plugin, fixture):
    if not isinstance(fixture,list):
        raise ValueError('Normalized fixture must be a list of index/name/value entries')
    params=plugin._parameters
    seen=set()
    for item in fixture:
        if not isinstance(item,dict) or set(item)!={'index','name','value'}:
            raise ValueError('Expected index, name, value')
        i,name,value=item['index'],item['name'],item['value']
        if type(i) is not int or i in seen or not 0<=i<len(params) or params[i].name!=name:
            raise ValueError('Unknown, duplicate or mismatched parameter identity: '+str(item))
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=1:
            raise ValueError('Normalized value outside [0,1]')
        seen.add(i)
        params[i].raw_value=float(value)
        if abs(float(params[i].raw_value)-value)>1e-5:
            raise RuntimeError('Normalized write not acknowledged: '+name)

def restore(plugin, state, pedalboard):
    # Calling the native descriptor avoids the Python mixin __setattr__ name search.
    pedalboard.VST3Plugin.raw_state.__set__(plugin,state)

def compare(before, after):
    if len(before)!=len(after):
        raise RuntimeError('Parameter count changed')
    return [(i,n,v,a[2]) for (i,n,v),a in zip(before,after)
            if (i,n)!=a[:2] or abs(v-a[2])>1e-5]
