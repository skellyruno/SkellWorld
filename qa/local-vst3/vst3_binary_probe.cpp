// Independent, minimal VST3 component host. Public SDK interfaces only.
// Effect smoke test; not a DAW, GUI, MIDI, controller, or state migration test.
#include "pluginterfaces/base/ipluginbase.h"
#include "pluginterfaces/vst/ivstcomponent.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "pluginterfaces/vst/ivsthostapplication.h"
#include <dlfcn.h>
#include <atomic>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace Steinberg;
using namespace Steinberg::Vst;
using Clock=std::chrono::steady_clock;
struct Host final:IHostApplication {
    std::atomic<uint32> refs{1};
    tresult PLUGIN_API queryInterface(const TUID id,void** obj) override {
        *obj=nullptr;
        if(!std::memcmp(id,INLINE_UID_OF(IHostApplication),16)||!std::memcmp(id,INLINE_UID_OF(FUnknown),16)){*obj=static_cast<IHostApplication*>(this);addRef();return kResultOk;}
        return kNoInterface;
    }
    uint32 PLUGIN_API addRef() override {return ++refs;}
    uint32 PLUGIN_API release() override {return --refs;}
    tresult PLUGIN_API getName(String128 name) override {const char16_t s[]=u"Skell binary probe";std::fill(name,name+128,0);std::copy(std::begin(s),std::end(s),name);return kResultOk;}
    tresult PLUGIN_API createInstance(TUID,TUID,void** obj) override {*obj=nullptr;return kNoInterface;}
};
static void check(tresult r,const char* stage){if(r!=kResultOk)throw std::runtime_error(std::string(stage)+": "+std::to_string(r));}
struct Buses {
    std::vector<AudioBusBuffers> buffers;
    std::vector<std::vector<std::vector<float>>> samples;
    std::vector<std::vector<float*>> ptrs;
    Buses(IComponent* c,BusDirection dir,int block){
        int n=c->getBusCount(kAudio,dir);if(n<0||n>64)throw std::runtime_error("Bus count");buffers.resize(n);samples.resize(n);ptrs.resize(n);
        for(int i=0;i<n;++i){BusInfo b{};check(c->getBusInfo(kAudio,dir,i,b),"bus info");if(b.channelCount<0||b.channelCount>64)throw std::runtime_error("Channel count");bool active=b.busType==kMain;check(c->activateBus(kAudio,dir,i,active),"activate bus");
            buffers[i].numChannels=b.channelCount;samples[i].resize(b.channelCount);ptrs[i].resize(b.channelCount);
            for(int j=0;j<b.channelCount;++j){samples[i][j].assign(block,0.f);ptrs[i][j]=active?samples[i][j].data():nullptr;}
            buffers[i].channelBuffers32=ptrs[i].data();
        }
    }
};
int main(int argc,char** argv){
    if(argc!=5){std::cerr<<"usage: vst3_binary_probe module.so rate block seconds\n";return 2;}
    try {
        int rate=std::stoi(argv[2]),block=std::stoi(argv[3]),seconds=std::stoi(argv[4]);if(rate<8000||rate>384000||block<1||block>8192||seconds<1||seconds>600)throw std::runtime_error("Invalid arguments");
        std::cout<<"DLOPEN\n"<<std::flush;void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib)throw std::runtime_error(dlerror());
        auto entry=reinterpret_cast<bool(*)(void*)>(dlsym(lib,"ModuleEntry"));auto leave=reinterpret_cast<bool(*)()>(dlsym(lib,"ModuleExit"));auto get=reinterpret_cast<IPluginFactory*(*)()>(dlsym(lib,"GetPluginFactory"));if(!entry||!leave||!get)throw std::runtime_error("Missing exports");if(!entry(lib))throw std::runtime_error("ModuleEntry");
        auto* f=get();if(!f)throw std::runtime_error("Factory null");PClassInfo info{};int count=0;for(int i=0;i<f->countClasses();++i){PClassInfo v{};check(f->getClassInfo(i,&v),"class info");if(!std::strcmp(v.category,kVstAudioEffectClass)){info=v;++count;}}
        if(count!=1)throw std::runtime_error("Expected exactly one audio component; add multi-class adapter");
        std::cout<<"CREATE "<<info.name<<'\n'<<std::flush;IComponent* c=nullptr;check(f->createInstance(info.cid,INLINE_UID_OF(IComponent),reinterpret_cast<void**>(&c)),"create component");if(!c)throw std::runtime_error("Null component");Host host;check(c->initialize(&host),"initialize");std::cout<<"INITIALIZED\n"<<std::flush;
        IAudioProcessor* p=nullptr;check(c->queryInterface(INLINE_UID_OF(IAudioProcessor),reinterpret_cast<void**>(&p)),"audio processor");if(!p)throw std::runtime_error("Null processor");check(p->canProcessSampleSize(kSample32),"float32 support");
        ProcessSetup setup{};setup.processMode=kRealtime;setup.symbolicSampleSize=kSample32;setup.maxSamplesPerBlock=block;setup.sampleRate=rate;check(p->setupProcessing(setup),"setup");Buses in(c,kInput,block),out(c,kOutput,block);if(in.buffers.empty()||out.buffers.empty())throw std::runtime_error("Not an audio effect");check(c->setActive(true),"activate");check(p->setProcessing(true),"start processing");
        ProcessData d{};d.processMode=kRealtime;d.symbolicSampleSize=kSample32;d.numInputs=in.buffers.size();d.numOutputs=out.buffers.size();d.inputs=in.buffers.data();d.outputs=out.buffers.data();double sum=0,worst=0;float peak=0;int calls=0,misses=0;int64 samples=0;const auto begin=Clock::now();
        for(int64 frame=0;frame<int64(rate)*seconds;frame+=block){d.numSamples=int(std::min<int64>(block,int64(rate)*seconds-frame));for(size_t b=0;b<in.samples.size();++b)for(size_t ch=0;ch<in.samples[b].size();++ch)if(in.ptrs[b][ch])for(int i=0;i<d.numSamples;++i)in.samples[b][ch][i]=.15f*std::sin((frame+i)*6.283185307179586*220/rate)*(ch?-.8f:1.f);for(size_t b=0;b<out.samples.size();++b)for(auto& ch:out.samples[b])std::fill(ch.begin(),ch.end(),NAN);
            auto start=Clock::now();check(p->process(d),"process");double dt=std::chrono::duration<double>(Clock::now()-start).count();sum+=dt;worst=std::max(worst,dt);misses+=dt>double(d.numSamples)/rate;++calls;
            for(size_t b=0;b<out.samples.size();++b)for(size_t ch=0;ch<out.samples[b].size();++ch)if(out.ptrs[b][ch])for(int i=0;i<d.numSamples;++i){float v=out.samples[b][ch][i];if(!std::isfinite(v))throw std::runtime_error("Nonfinite/unwritten output");peak=std::max(peak,std::abs(v));++samples;}
        }
        auto latency=p->getLatencySamples();check(p->setProcessing(false),"stop");check(c->setActive(false),"deactivate");p->release();check(c->terminate(),"terminate");c->release();f->release();if(!leave())throw std::runtime_error("ModuleExit");dlclose(lib);
        std::cout<<"PASS rate="<<rate<<" block="<<block<<" seconds="<<seconds<<" callbacks="<<calls<<" output_samples="<<samples<<" latency="<<latency<<" peak="<<peak<<" process_sum_ms="<<1000*sum<<" worst_process_ms="<<1000*worst<<" unpaced_budget_exceedances="<<misses<<" total_wall_ms="<<1000*std::chrono::duration<double>(Clock::now()-begin).count()<<'\n';return samples>0?0:1;
    }catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}
}
