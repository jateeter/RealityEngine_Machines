#include "observation_validity_gate.hpp"
#include "reality/json.hpp"
#include <fstream>
#include <iostream>
#include <memory>
#include <thread>
using namespace reality;
std::string read(const char*p){std::ifstream f(p);if(!f)throw std::runtime_error("Missing probe input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){try{
 if(argc!=4)throw std::runtime_error("Expected paths");const auto raw=read(argv[1]);auto doc=json::parse(read(argv[2]));Json::Array rows;
 for(const auto& c:doc.at("cases").array()){
  const auto key=c.at("id").as_string();const auto id=c.object().count("scenario")?c.at("scenario").as_string():key;auto frame=json::to_numbers(c.at("input"));const auto held=json::to_numbers(c.at("held"));
  auto machine=load_machine_from_json_string(raw,"test-only-voter-gate");PerceptualSpaceRuntime re(98032);re.add_machine(machine);PerceptionEngine pe(98032);
  const bool realClock=id.rfind("real-",0)==0;const long ttl=id=="source-ttl-expired"?50:30000,lease=realClock?1000:(id=="source-ttl-expired"?20:100);long long clock=100;int owners=0,callbacks=0;
  SourceConfig s;s.id="energy.source";s.name="energy.source";s.kind="sensor";s.sensorId="energy.sensor";s.region={97984,32};s.ttlMs=ttl;pe.add_source(s);
  const energy::ObservationBinding binding{s.id,s.sensorId,"epoch","revision",machine.id,s.region,ttl};
  auto create=[&]{return std::make_unique<energy::ObservationValidityGate>(pe,re,binding,lease,[&]{return realClock?std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count():clock;});};auto gate=create();
  auto owner=[&]{++owners;if(id=="real-owner-delay"&&owners==2)std::this_thread::sleep_for(std::chrono::milliseconds(1050));return id!="owner-denied"&&(id!="owner-lost-at-use"||owners==1);};
  auto consume=[&]{const auto before=callbacks;if(!owner()){gate->revoke();return false;}gate->consumeSimulation("epoch","revision",[&]{if(owner()&&gate->validAfterOwnerCheck())++callbacks;else gate->revoke();});return callbacks>before;};
  if(id=="revoked")gate->revoke();if(id=="short-frame")frame.pop_back();if(id=="nonbinary")frame[17]=0.5;
  bool ingested=id!="never-fed"&&gate->ingest(id=="wrong-epoch"?"wrong":"epoch",id=="wrong-revision"?"wrong":"revision",frame);
  if(id=="zero-after-eligible"){if(!consume())throw std::runtime_error("Eligible warmup failed");frame=Vector(32,0);ingested=gate->ingest("epoch","revision",frame);}
  if(id=="lease-expired"||id=="fresh-after-expiry")clock=200;
  if(id=="clock-regressed")clock=99;
  if(id=="paused")pe.deactivate_source(s.id);
  if(id=="removed")pe.remove_source(s.id);
  if(id=="value-mutated")pe.update_sensor_value(s.sensorId,held);
  if(id=="sensor-alias"||id=="active-overlap"){
   SourceConfig other=s;other.id="other";other.name="other";if(id=="active-overlap")other.sensorId="other.sensor";pe.add_source(other);
   if(id=="active-overlap")pe.update_sensor_value(other.sensorId,held);
  }
  if(id=="composition-mutated"){pe.set_osre_fold_ops(std::map<int,std::string>{{97984+17,"or"}});Vector seed(98032,0);seed[97984+17]=1;pe.update_from_perceptual_space(seed);}
  if(id=="restarted")gate=create();
  if(id=="bad-ingress-clears-lease")ingested=gate->ingest("wrong","revision",frame);
  if(id=="revoked-cannot-reingest"){gate->revoke();ingested=gate->ingest("epoch","revision",frame);}
  if(id=="source-ttl-expired")std::this_thread::sleep_for(std::chrono::milliseconds(80));
  if(id=="real-expired"||id=="real-fresh-recovery")std::this_thread::sleep_for(std::chrono::milliseconds(1050));
  const bool first=consume();bool second=false;
  if(id=="repeat-live")second=consume();
  if(id=="fresh-after-expiry"){clock=201;gate->ingest("epoch","revision",frame);second=consume();}
  if(id=="real-fresh-recovery"){gate->ingest("epoch","revision",frame);second=consume();}
  Json::Array values{ingested?1:0,first?1:0,second?1:0};for(int i=3;i<16;++i)values.push_back(0);
  rows.push_back(Json::Object{{"id",key},{"output",values}});
 }
 std::ofstream out(argv[3]);out<<json::stringify(Json::Object{{"voter","cpp"},{"cases",rows}});return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
