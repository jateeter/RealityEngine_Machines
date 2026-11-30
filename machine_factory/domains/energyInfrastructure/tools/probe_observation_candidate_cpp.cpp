// Isolated native C++ core rehearsal. No servers, PE writers or operating authority.
#include "reality/json.hpp"
#include "reality/reality.hpp"
#include <algorithm>
#include <fstream>
#include <iostream>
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
  Json result=Json::Object{{"result","PASS"},{"nativeFixturesPassed",passed},{"requiredDimension",timeline.required_dimension()},
   {"inputOffset",map.input.offset},{"outputOffset",map.output.offset},{"unmatchedEmittedNewOutput",false},
   {"priorOutputSeedOnUnmatched",json::numbers(retained)},{"zeroSeedOnUnmatched",json::numbers(slice(zero.perceptualSpace,map.output.offset,map.output.length))},
   {"priorEligibleOutputRetained",retained==slice(first.perceptualSpace,map.output.offset,map.output.length)},
   {"repeatedEligibleEmittedNewOutput",repeated.machineResults.at(machine.id).transitionResult.machineOutput.has_value()},
   {"explicitHoldReplacedEligible",true},{"explicitUnknownReplacedHold",true},{"eligibleClassificationRestored",true},
   {"activationAllowed",false},{"nativeCoreExecuted",true},{"httpServerStarted",false},{"peSourceRegistrationPerformed",false},{"runtimeSourceActivationPerformed",false},{"controlAction","DENY"},{"behavioralCasesRun",0}};
  std::cout<<json::stringify(result)<<"\n";
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
