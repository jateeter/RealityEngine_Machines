// Isolated native RE/PE core rehearsal. No services or operating authority.
#include "reality/json.hpp"
#include "reality/reality.hpp"
#include "observation_validity_gate.hpp"
#include <algorithm>
#include <chrono>
#include <thread>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
using namespace reality;
namespace {
std::string read_file(const char* path) { std::ifstream f(path); if(!f)throw std::runtime_error("Missing candidate");return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()}; }
void require(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
Vector slice(const Vector& v,int offset,int length){return {v.begin()+offset,v.begin()+offset+length};}
Vector place(const Machine& m,const Vector& relative,const Vector* seed=nullptr){
 const auto map=*m.perceptualMapping;Vector v=seed?*seed:Vector(map.output.offset+map.output.length,0.0);
 require(relative.size()==static_cast<size_t>(map.input.length),"Input width mismatch");
 std::copy(relative.begin(),relative.end(),v.begin()+map.input.offset);return v;
}
}
int main(int argc,char** argv){
 try{
  require(argc==2,"Expected candidate path");const auto raw=read_file(argv[1]);const auto doc=json::parse(raw);auto machine=load_machine_from_json_string(raw);
  require(machine.perceptualMapping.has_value(),"Candidate has no native mapping");const auto map=*machine.perceptualMapping;
  require(map.input.offset==97984&&map.input.length==32&&map.output.offset==98016&&map.output.length==16,"Candidate mapping mismatch");
  int passed=0;Vector eligible,held,unknown;
  for(const auto& fixture:doc.at("machine").at("inputSequences").array()){
   const auto input=json::to_numbers(fixture.at("events").array().at(0));const auto expected=json::to_numbers(json::parse(fixture.at("metadata").at("expectedOutputVector").as_string()));
   PerceptualSpaceRuntime runtime(map.output.offset+map.output.length);runtime.add_machine(machine);
   auto step=runtime.process_immediate(place(machine,input));const auto& result=step.machineResults.at(machine.id);
   require(result.transitionResult.machineOutput.has_value(),"Native fixture emitted no output");
   require(result.transitionResult.machineOutput->vector==expected,"Native fixture output mismatch");
   require(result.mergedOutputVector.has_value()&&*result.mergedOutputVector==expected,"Native merged output mismatch");
   require(slice(step.perceptualSpace,map.output.offset,map.output.length)==expected,"Native output region mismatch");
   require(runtime.required_dimension()==98032,"Native required dimension mismatch");
   if(expected[2]==1.0)eligible=input;
   if(expected[1]==1.0)held=input;
   if(expected[0]==1.0)unknown=input;
   ++passed;
  }
  require(passed==97&&!eligible.empty(),"Native fixture coverage mismatch");
  PerceptualSpaceRuntime timeline(98032);timeline.add_machine(machine);auto first=timeline.process_immediate(place(machine,eligible));
  auto seeded=place(machine,Vector(32,0.0),&first.perceptualSpace);auto unmatched=timeline.process_immediate(seeded);
  require(!unmatched.machineResults.at(machine.id).transitionResult.machineOutput.has_value(),"Unexpected invalid-input match");
  const auto retained=slice(unmatched.perceptualSpace,map.output.offset,map.output.length);
  PerceptualSpaceRuntime clean(98032);clean.add_machine(machine);auto zero=clean.process_immediate(place(machine,Vector(32,0.0)));
  PerceptualSpaceRuntime transitions(98032);transitions.add_machine(machine);
  auto good=transitions.process_immediate(place(machine,eligible));
  auto repeated=transitions.process_immediate(place(machine,eligible,&good.perceptualSpace));
  auto hold=transitions.process_immediate(place(machine,held,&repeated.perceptualSpace));
  auto unknownStep=transitions.process_immediate(place(machine,unknown,&hold.perceptualSpace));
  auto restored=transitions.process_immediate(place(machine,eligible,&unknownStep.perceptualSpace));
  require(slice(hold.perceptualSpace,map.output.offset,16)==Vector({0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0}),"Explicit HOLD failed to replace eligible output");
  require(slice(unknownStep.perceptualSpace,map.output.offset,16)==Vector({1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}),"Explicit UNKNOWN failed to replace held output");
  require(slice(restored.perceptualSpace,map.output.offset,16)==Vector({0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0}),"Eligible classification recovery mismatch");
  // Exercise the actual native PE source store/assembler and RE feedback loop.
  PerceptionEngine pe(98032);PerceptualSpaceRuntime composed(98032);composed.add_machine(machine);
  SourceConfig sensor;sensor.kind="sensor";sensor.id="test-only-energy-observation";
  sensor.name="TEST_ONLY energy observation";sensor.sensorId="test-only-energy-writer";
  sensor.region=map.input;sensor.ttlMs=250;
  pe.add_source(sensor);
  require(!to_json(*pe.get_source(sensor.id)).at("active").as_bool(),"Never-fed sensor advertised active");
  require(pe.update_sensor_value(sensor.sensorId,eligible),"Native sensor ingress failed");
  auto live=composed.process_immediate(pe.assemble_vector());pe.update_from_perceptual_space(live.perceptualSpace);
  require(slice(live.perceptualSpace,map.output.offset,16)==Vector({0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0}),"PE ingress did not classify eligible");
  const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(5);
  while(to_json(*pe.get_source(sensor.id)).at("active").as_bool()&&std::chrono::steady_clock::now()<deadline)
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
  require(!to_json(*pe.get_source(sensor.id)).at("active").as_bool(),"Native sensor did not expire within bound");
  const auto expiredInput=pe.assemble_vector();
  require(slice(expiredInput,map.input.offset,32)==Vector(32,0.0),"Expired sensor did not zero its input region");
  auto expired=composed.process_immediate(expiredInput);pe.update_from_perceptual_space(expired.perceptualSpace);
  require(!expired.machineResults.at(machine.id).transitionResult.machineOutput.has_value(),"Expired zero frame unexpectedly matched");
  const bool expiredRetained=slice(expired.perceptualSpace,map.output.offset,16)==slice(live.perceptualSpace,map.output.offset,16);
  require(expiredRetained,"Native expiry retention behavior changed; reassess oracle");
  // Fresh ingress recovers data classification, not authorization or incident recovery.
  require(pe.update_sensor_value(sensor.sensorId,eligible),"Native recovery ingress failed");
  auto recovered=composed.process_immediate(pe.assemble_vector());pe.update_from_perceptual_space(recovered.perceptualSpace);
  require(recovered.machineResults.at(machine.id).transitionResult.machineOutput.has_value(),"Native data recovery did not emit");
  require(pe.deactivate_source(sensor.id),"Native source deactivation failed");
  const auto pausedInput=pe.assemble_vector();
  const bool pausedInputRetained=slice(pausedInput,map.input.offset,32)==eligible;
  auto paused=composed.process_immediate(pausedInput);pe.update_from_perceptual_space(paused.perceptualSpace);
  const bool pausedEmitted=paused.machineResults.at(machine.id).transitionResult.machineOutput.has_value();
  require(pausedInputRetained&&pausedEmitted&&slice(paused.perceptualSpace,map.output.offset,16)==slice(live.perceptualSpace,map.output.offset,16),"Native deactivation feedback behavior changed; reassess oracle");
  require(pe.remove_source(sensor.id)&&!pe.get_source(sensor.id).has_value(),"Native source removal failed");
  const auto removedInput=pe.assemble_vector();
  auto removed=composed.process_immediate(removedInput);
  const bool removedInputRetained=slice(removedInput,map.input.offset,32)==eligible;
  const bool removedEmitted=removed.machineResults.at(machine.id).transitionResult.machineOutput.has_value();
  require(removedInputRetained&&removedEmitted&&slice(removed.perceptualSpace,map.output.offset,16)==slice(live.perceptualSpace,map.output.offset,16),"Native removal feedback behavior changed; reassess oracle");
  // The gate consults the real native source store at use time; callbacks are
  // counter-only stand-ins for local simulator steps, never device commands.
  PerceptionEngine gatedPe(98032);PerceptualSpaceRuntime gatedRe(98032);gatedRe.add_machine(machine);
  SourceConfig gs=sensor;gs.id="test-only-gated-source";gs.sensorId="test-only-gated-writer";gs.ttlMs=60000;
  gatedPe.add_source(gs);
  long long gateNow=1000;int simulationCalls=0;int gateScenarios=0;
  auto callback=[&]{++simulationCalls;};
  energy::ObservationBinding binding{gs.id,gs.sensorId,"epoch-1","revision-1",machine.id,map.input,60000};
  energy::ObservationValidityGate gate(gatedPe,gatedRe,binding,100,[&]{return gateNow;});
  auto denied=[&](const std::string& epoch="epoch-1",const std::string& revision="revision-1"){
    const auto before=simulationCalls;const auto d=gate.consumeSimulation(epoch,revision,callback);
    require(!d.invoked&&simulationCalls==before,"Denied validity check invoked simulation callback");++gateScenarios;
  };
  denied();
  require(gate.ingest("epoch-1","revision-1",eligible),"Gate rejected fresh native ingress");
  require(gate.consumeSimulation("epoch-1","revision-1",callback).invoked&&simulationCalls==1,"Fresh gate did not invoke local simulation");++gateScenarios;
  denied("old-epoch");denied("epoch-1","old-revision");
  gateNow=1100;denied();
  require(to_json(*gatedPe.get_source(gs.id)).at("active").as_bool(),"Independent lease test unexpectedly relied on native TTL expiry");
  require(gate.ingest("epoch-1","revision-1",eligible),"Gate data refresh failed");
  require(gatedPe.deactivate_source(gs.id),"Gate test deactivation failed");denied();
  require(gate.ingest("epoch-1","revision-1",eligible),"Gate explicit ingress after deactivation failed");
  require(gatedPe.remove_source(gs.id),"Gate test removal failed");denied();
  gatedPe.add_source(gs);denied(); // Recreating the source cannot recreate a lease.
  require(gate.ingest("epoch-1","revision-1",held),"Gate rejected structurally valid held frame");denied();
  require(gate.ingest("epoch-1","revision-1",eligible),"Gate data refresh failed");
  SourceConfig contender=gs;contender.id="test-only-contender";
  gatedPe.add_source(contender);denied(); // Duplicate sensor identity, even before it is fed.
  require(gatedPe.remove_source(contender.id),"Gate contender cleanup failed");
  require(gate.ingest("epoch-1","revision-1",eligible),"Gate data refresh failed");
  gateNow=1099;denied(); // A regressing monotonic clock invalidates the lease.
  gateNow=1200;require(gate.ingest("epoch-1","revision-1",eligible),"Gate clock recovery requires fresh ingress");
  energy::ObservationValidityGate restarted(gatedPe,gatedRe,binding,100,[&]{return gateNow;});
  const auto beforeRestart=simulationCalls;
  require(!restarted.consumeSimulation("epoch-1","revision-1",callback).invoked&&simulationCalls==beforeRestart,"Restart restored a prior lease");++gateScenarios;
  for(const auto& invalid : std::vector<Vector>{Vector(31,0.0),Vector(32,std::numeric_limits<double>::quiet_NaN()),Vector(32,0.5)}) {
    require(gate.ingest("epoch-1","revision-1",eligible),"Malformed ingress test setup failed");
    require(!gate.ingest("epoch-1","revision-1",invalid),"Malformed ingress renewed lease");denied();
  }
  require(gate.ingest("epoch-1","revision-1",eligible),"Wrong writer test setup failed");
  require(!gate.ingest("old-epoch","revision-1",eligible),"Wrong writer renewed lease");denied();
  require(gate.ingest("epoch-1","revision-1",eligible),"Native bypass test setup failed");
  require(gatedPe.update_sensor_value(gs.sensorId,held),"Native bypass test update failed");denied();
  require(gate.ingest("epoch-1","revision-1",eligible),"Overlap test setup failed");
  contender.sensorId="test-only-other-writer";gatedPe.add_source(contender);
  require(gatedPe.update_sensor_value(contender.sensorId,eligible),"Overlap test ingress failed");denied();
  require(gatedPe.remove_source(contender.id),"Overlap source cleanup failed");
  require(gate.ingest("epoch-1","revision-1",eligible),"Region test setup failed");
  auto moved=*gatedPe.get_source(gs.id);moved.region.offset+=1;gatedPe.add_source(moved);denied();
  gatedPe.add_source(gs);
  int clockReads=0;
  energy::ObservationValidityGate midStep(gatedPe,gatedRe,binding,100,[&]{return ++clockReads<3?1200LL:1300LL;});
  require(midStep.ingest("epoch-1","revision-1",eligible),"Mid-step expiry test ingress failed");
  const auto beforeMidStep=simulationCalls;
  const auto midResult=midStep.consumeSimulation("epoch-1","revision-1",callback);
  require(!midResult.invoked&&midResult.reason=="VALIDITY_LOST_DURING_EVALUATION"&&simulationCalls==beforeMidStep,"Mid-step expiry invoked callback");++gateScenarios;
  gate.revoke();denied();
  require(!gate.ingest("epoch-1","revision-1",eligible),"Revoked writer renewed lease");++gateScenarios;
  auto nextBinding=binding;nextBinding.writerEpoch="epoch-2";
  energy::ObservationValidityGate defaultClockGate(gatedPe,gatedRe,nextBinding,100);
  const auto beforeNewWriter=simulationCalls;
  require(!defaultClockGate.consumeSimulation("epoch-2","revision-1",callback).invoked&&simulationCalls==beforeNewWriter,"New writer inherited old lease");++gateScenarios;
  require(!defaultClockGate.ingest("epoch-1","revision-1",eligible),"New gate accepted old epoch");++gateScenarios;
  require(defaultClockGate.ingest("epoch-2","revision-1",eligible)&&defaultClockGate.consumeSimulation("epoch-2","revision-1",callback).invoked&&simulationCalls==2,"Default monotonic clock or new writer refresh failed");++gateScenarios;
  require(gateScenarios==25&&simulationCalls==2,"Gate scenario coverage mismatch");
  Json result=Json::Object{{"result","PASS"},{"nativeFixturesPassed",passed},{"requiredDimension",timeline.required_dimension()},
   {"inputOffset",map.input.offset},{"outputOffset",map.output.offset},{"unmatchedEmittedNewOutput",false},
   {"priorOutputSeedOnUnmatched",json::numbers(retained)},{"zeroSeedOnUnmatched",json::numbers(slice(zero.perceptualSpace,map.output.offset,map.output.length))},
   {"priorEligibleOutputRetained",retained==slice(first.perceptualSpace,map.output.offset,map.output.length)},
   {"repeatedEligibleEmittedNewOutput",repeated.machineResults.at(machine.id).transitionResult.machineOutput.has_value()},
   {"explicitHoldReplacedEligible",true},{"explicitUnknownReplacedHold",true},{"eligibleClassificationRestored",true},
   {"activationAllowed",false},{"nativeCoreExecuted",true},{"httpServerStarted",false},{"peServiceSourceRegistrationPerformed",false},{"acceptedDomainSourceActivationPerformed",false},
   {"nativePeCoreSourceRegistrationPerformed",true},{"nativePeCoreSensorIngressPerformed",true},
   {"nativePeSensorTTLms",250},{"expiredSensorReportedInactive",true},{"expiredInputZeroed",true},
   {"expiredOutputRetainedEligible",expiredRetained},{"expiredEmittedNewOutput",false},
   {"deactivatedInputRetainedEligible",pausedInputRetained},{"deactivatedEmittedNewOutput",pausedEmitted},
   {"removedInputRetainedEligible",removedInputRetained},{"removedEmittedNewOutput",removedEmitted},
   {"freshIngressRecoveredDataClassification",true},{"operationalLeaseEnforcementImplemented",false},{"nativeSimulationValidityGateImplemented",true},
   {"nativeSimulationGateScenariosPassed",gateScenarios},{"simulationCallbacksInvoked",simulationCalls},
   {"simulationCallbacksOnDenial",0},{"operatingCommandGatewayImplemented",false},{"controlAction","DENY"},{"behavioralCasesRun",0}};
  std::cout<<json::stringify(result)<<"\n";
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
