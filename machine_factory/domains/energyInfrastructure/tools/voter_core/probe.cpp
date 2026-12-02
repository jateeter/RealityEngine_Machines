// TEST_ONLY direct candidate classification; no services, lease or operating authority.
#include "reality/reality.hpp"
#include "reality/json.hpp"
#include <fstream>
#include <iostream>
using namespace reality;
std::string read(const char* p){std::ifstream f(p);if(!f)throw std::runtime_error("Missing probe input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){try{
 if(argc!=4)throw std::runtime_error("Expected candidate, cases and result paths");
 auto raw=read(argv[1]);if(json::parse(raw).at("machine").at("id").as_string()!="ENI_EXT_ObservationQualification")throw std::runtime_error("Candidate identity mismatch");auto machine=load_machine_from_json_string(raw,"test-only-voter-core-candidate");if(machine.id!="test-only-voter-core-candidate")throw std::runtime_error("Runtime identity mismatch");auto cases=json::parse(read(argv[2]));Json::Array results;
 for(const auto& fixture:cases.at("cases").array()){
  PerceptualSpaceRuntime runtime(98032);runtime.add_machine(machine);Vector frame(98032,0);
  auto input=json::to_numbers(fixture.at("input"));auto seed=json::to_numbers(fixture.at("seedOutput"));
  if(input.size()!=32||seed.size()!=16)throw std::runtime_error("Probe dimensions");
  std::copy(input.begin(),input.end(),frame.begin()+97984);std::copy(seed.begin(),seed.end(),frame.begin()+98016);
  auto step=runtime.process_immediate(frame);Json::Array output;
  for(int i=98016;i<98032;++i)output.push_back(step.perceptualSpace.at(i));
  results.push_back(Json::Object{{"id",fixture.at("id").as_string()},{"output",output}});
 }
 std::ofstream out(argv[3]);out<<json::stringify(Json::Object{{"voter","cpp"},{"cases",results}});return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
