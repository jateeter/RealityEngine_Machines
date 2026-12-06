// In-process C ABI for the isolated simulation owner, not a network service.
#include "observation_validity_gate.hpp"
#include "reality/json.hpp"
#include <fstream>
#include <memory>
#include <mutex>
#include <string>
using namespace reality;
namespace {
long long wall_ms(){return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::system_clock::now().time_since_epoch()).count();}
struct Core {
  std::mutex mutex;
  PerceptionEngine pe{98032};
  PerceptualSpaceRuntime re{98032};
  std::unique_ptr<energy::ObservationValidityGate> gate;
  std::string epoch,revision,result;
  long leaseMs;
  std::string sourceId;
  int callbacks=0;
  long long observed=0;long uncertainty=0,maxAge=0;
  bool sampleFresh()const{const auto n=wall_ms();return n>=observed&&n-observed+uncertainty<=maxAge;}
  Core(const char* path,const char* writer,const char* rev,long lease,bool operating=false):epoch(writer),revision(rev),leaseMs(lease){
    std::ifstream file(path);if(!file)throw std::runtime_error("Candidate unavailable");
    std::string bytes{std::istreambuf_iterator<char>(file),std::istreambuf_iterator<char>()};
    if(bytes.size()>1048576)throw std::runtime_error("Candidate bound exceeded");
    if(json::parse(bytes).at("machine").at("id").as_string()!="ENI_EXT_ObservationQualification")throw std::runtime_error("Candidate source identity mismatch");
    auto machine=load_machine_from_json_string(bytes,"test-only-native-ingress-candidate");
    if(!machine.perceptualMapping)throw std::runtime_error("Candidate identity mismatch");
    const auto map=*machine.perceptualMapping;
    if(map.input.offset!=97984||map.input.length!=32||map.output.offset!=98016||map.output.length!=16)throw std::runtime_error("Candidate mapping mismatch");
    re.add_machine(machine);
    SourceConfig s;s.id=operating?"energy-infrastructure.REF01.observation."+revision.substr(0,12):"test-only-authenticated-observation";s.name=operating?"TEST_ONLY operating-service candidate observation":"TEST_ONLY authenticated observation";
    s.kind="sensor";s.sensorId="test-only-authenticated-writer";s.region=map.input;s.ttlMs=operating?1000:30000;pe.add_source(s);sourceId=s.id;
    gate=std::make_unique<energy::ObservationValidityGate>(pe,re,energy::ObservationBinding{s.id,s.sensorId,epoch,revision,machine.id,map.input,s.ttlMs},leaseMs);
  }
  const char* reply(bool ingested,bool invoked,const std::string& reason){
    result=json::stringify(Json::Object{{"ingested",ingested},{"simulationInvoked",invoked},{"reason",reason},{"simulationCallbacks",callbacks},
      {"nativePeCoreSourceRegistered",true},{"acceptedDomainSourceActivationPerformed",false},{"controlAction","DENY"},{"behavioralCasesRun",0}});
    return result.c_str();
  }
};
}
extern "C" {
void* energy_core_create_service(const char* candidate,const char* epoch,const char* revision,long leaseMs){
  try{if(!candidate||!epoch||!revision||std::string(epoch).size()>80||std::string(revision).size()!=64||leaseMs!=1000)return nullptr;return new Core(candidate,epoch,revision,leaseMs,true);}catch(...){return nullptr;}
}
const char* energy_core_source_state(void* handle,int retire){
  if(!handle)return nullptr;auto& c=*static_cast<Core*>(handle);std::lock_guard<std::mutex> lock(c.mutex);
  try{
    if(retire){c.gate->revoke();c.pe.deactivate_source(c.sourceId);c.pe.remove_source(c.sourceId);}
    auto source=c.pe.get_source(c.sourceId);
    c.result=json::stringify(Json::Object{{"sourceId",c.sourceId},{"registered",bool(source)},
      {"source",source?to_json(*source):Json(nullptr)},{"controlAction","DENY"},
      {"acceptedDomainSourceActivationPerformed",false},{"behavioralCasesRun",0}});return c.result.c_str();
  }catch(...){return nullptr;}
}
void* energy_core_create(const char* candidate,const char* epoch,const char* revision,long leaseMs){
  try{if(!candidate||!epoch||!revision||std::string(epoch).size()>80||std::string(revision).size()!=64)return nullptr;return new Core(candidate,epoch,revision,leaseMs);}catch(...){return nullptr;}
}
const char* energy_core_deliver(void* handle,const double* frame,int length,long long observedMs,long uncertaintyMs,long maxAgeMs,int(*ownerValid)()){
  if(!handle)return nullptr;auto& c=*static_cast<Core*>(handle);std::lock_guard<std::mutex> lock(c.mutex);
  try{
    const auto now=wall_ms();
    if(!ownerValid||!ownerValid()||!frame||length!=32||observedMs<0||observedMs>now||uncertaintyMs<0||uncertaintyMs>100||maxAgeMs<1||maxAgeMs>3600000||
       now-observedMs+uncertaintyMs+c.leaseMs>maxAgeMs){c.gate->revoke();return c.reply(false,false,"SAMPLE_TOO_OLD_FOR_LEASE");}
    const bool ingested=c.gate->ingest(c.epoch,c.revision,Vector(frame,frame+length));
    if(!ingested){c.gate->revoke();return c.reply(false,false,"NATIVE_INGRESS_REFUSED");}
    c.observed=observedMs;c.uncertainty=uncertaintyMs;c.maxAge=maxAgeMs;
    bool invoked=false;
    auto decision=c.gate->consumeSimulation(c.epoch,c.revision,[&]{
      if(ownerValid()&&c.gate->validAfterOwnerCheck()&&c.sampleFresh()){++c.callbacks;invoked=true;}
    });
    if(decision.invoked&&!invoked){c.gate->revoke();return c.reply(true,false,"OWNER_OR_SAMPLE_INVALID_AT_USE");}
    return c.reply(true,invoked,decision.reason);
  }catch(...){c.gate->revoke();return c.reply(false,false,"NATIVE_EXCEPTION_DENIED");}
}
const char* energy_core_attempt(void* handle,int(*ownerValid)()){
  if(!handle)return nullptr;auto& c=*static_cast<Core*>(handle);std::lock_guard<std::mutex> lock(c.mutex);
  try{bool invoked=false,ownerRefused=false;auto d=c.gate->consumeSimulation(c.epoch,c.revision,[&]{ownerRefused=!ownerValid||!ownerValid();if(!ownerRefused&&c.gate->validAfterOwnerCheck()&&c.sampleFresh()){++c.callbacks;invoked=true;}});if(d.invoked&&!invoked)c.gate->revoke();return c.reply(false,invoked,ownerRefused?"OWNER_INVALID_AT_USE":(d.invoked&&!invoked?"LEASE_OR_SAMPLE_INVALID_AT_USE":d.reason));}
  catch(...){c.gate->revoke();return c.reply(false,false,"NATIVE_EXCEPTION_DENIED");}
}
void energy_core_revoke(void* handle){if(handle){auto& c=*static_cast<Core*>(handle);std::lock_guard<std::mutex> lock(c.mutex);c.gate->revoke();}}
void energy_core_destroy(void* handle){delete static_cast<Core*>(handle);}
}
