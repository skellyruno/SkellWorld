// Independent diagnostic for VST3 controller creation and metadata. No audio/GUI claims.
#include "pluginterfaces/base/ipluginbase.h"
#include "pluginterfaces/vst/ivstcomponent.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "pluginterfaces/vst/ivsteditcontroller.h"
#include "pluginterfaces/vst/ivsthostapplication.h"
#include "pluginterfaces/vst/ivstmessage.h"
#include <dlfcn.h>
#include <atomic>
#include <chrono>
#include <cstring>
#include <iostream>
#include <set>
#include <stdexcept>
#include <algorithm>
#include <cmath>
using namespace Steinberg; using namespace Steinberg::Vst;
struct Host final:IHostApplication {
 std::atomic<uint32> refs{1};
 tresult PLUGIN_API queryInterface(const TUID id,void** o) override{*o=nullptr;if(!std::memcmp(id,INLINE_UID_OF(IHostApplication),16)||!std::memcmp(id,INLINE_UID_OF(FUnknown),16)){*o=static_cast<IHostApplication*>(this);addRef();return kResultOk;}return kNoInterface;}
 uint32 PLUGIN_API addRef() override{return ++refs;} uint32 PLUGIN_API release() override{return --refs;}
 tresult PLUGIN_API getName(String128 n) override{const char16_t s[]=u"Skell controller QA";std::fill(n,n+128,0);std::copy(std::begin(s),std::end(s),n);return kResultOk;}
 tresult PLUGIN_API createInstance(TUID,TUID,void**o)override{*o=nullptr;return kNoInterface;}
};
void check(tresult r,const char* s){if(r!=kResultOk)throw std::runtime_error(std::string(s)+": "+std::to_string(r));}
int main(int argc,char** argv){if(argc!=2)return 2;try{
 auto lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib)throw std::runtime_error(dlerror());
 auto entry=(bool(*)(void*))dlsym(lib,"ModuleEntry");auto leave=(bool(*)())dlsym(lib,"ModuleExit");auto get=(IPluginFactory*(*)())dlsym(lib,"GetPluginFactory");if(!entry||!leave||!get||!entry(lib))throw std::runtime_error("module entry");
 auto f=get();if(!f)throw std::runtime_error("factory");PClassInfo info{};int count=0;for(int i=0;i<f->countClasses();++i){PClassInfo x{};check(f->getClassInfo(i,&x),"class info");if(!std::strcmp(x.category,kVstAudioEffectClass)){info=x;count++;}}
 if(count!=1)throw std::runtime_error("requires single audio component");
 Host host;IComponent* c=nullptr;check(f->createInstance(info.cid,INLINE_UID_OF(IComponent),(void**)&c),"component create");check(c->initialize(&host),"component init");std::cout<<"COMPONENT_INITIALIZED\n"<<std::flush;
 IEditController* e=nullptr;bool separate=c->queryInterface(INLINE_UID_OF(IEditController),(void**)&e)!=kResultOk;
 if(separate){TUID id{};check(c->getControllerClassId(id),"controller class");std::cout<<"CONTROLLER_CREATE\n"<<std::flush;check(f->createInstance(id,INLINE_UID_OF(IEditController),(void**)&e),"controller create");std::cout<<"CONTROLLER_INITIALIZE\n"<<std::flush;check(e->initialize(&host),"controller init");}
 IConnectionPoint *a=nullptr,*b=nullptr;bool connected=false;
 if(separate&&c->queryInterface(INLINE_UID_OF(IConnectionPoint),(void**)&a)==kResultOk&&e->queryInterface(INLINE_UID_OF(IConnectionPoint),(void**)&b)==kResultOk){check(a->connect(b),"connect component");check(b->connect(a),"connect controller");connected=true;}
 std::cout<<"CONTROLLER_INITIALIZED\n"<<std::flush;auto begin=std::chrono::steady_clock::now();auto n=e->getParameterCount();if(n<0||n>100000)throw std::runtime_error("parameter count");std::cout<<"PARAMETERS "<<n<<'\n'<<std::flush;std::set<ParamID> ids;int strings=0,automatable=0,unsupportedStrings=0;
 for(int i=0;i<n;++i){ParameterInfo p{};check(e->getParameterInfo(i,p),"parameter info");if(!ids.insert(p.id).second||!std::isfinite(p.defaultNormalizedValue)||p.defaultNormalizedValue<0||p.defaultNormalizedValue>1||p.stepCount<0)throw std::runtime_error("invalid parameter metadata");if(p.flags&ParameterInfo::kCanAutomate)++automatable;for(double v:{0.,.5,1.}){String128 s{};if(e->getParamStringByValue(p.id,v,s)==kResultOk)++strings;else ++unsupportedStrings;}if(i%500==0)std::cout<<"ENUMERATED "<<i<<'\n'<<std::flush;}
 auto ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count();if(connected){check(b->disconnect(a),"disconnect controller");check(a->disconnect(b),"disconnect component");}if(a)a->release();if(b)b->release();if(separate)check(e->terminate(),"controller terminate");e->release();check(c->terminate(),"component terminate");c->release();f->release();if(!leave())throw std::runtime_error("module exit");dlclose(lib);std::cout<<"PASS parameters="<<n<<" unique_ids="<<ids.size()<<" automatable="<<automatable<<" text_conversions="<<strings<<" unsupported_text_conversions="<<unsupportedStrings<<" enumeration_ms="<<ms<<"\n";return 0;
 }catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}
