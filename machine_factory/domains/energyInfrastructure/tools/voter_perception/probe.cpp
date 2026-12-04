// Isolated native PE source lifecycle, optionally bridged into the native RE.
#include "reality/reality.hpp"
#include "reality/json.hpp"
#include <algorithm>
#include <fstream>
#include <thread>
#include <iostream>
using namespace reality;
std::string read(const char*p){std::ifstream f(p);if(!f)throw std::runtime_error("Missing input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){try{
 if(argc!=4)throw std::runtime_error("Expected paths");auto raw=read(argv[1]);auto cases=json::parse(read(argv[2]));Json::Array rows;
 for(const auto& c:cases.at("cases").array()){
  auto id=c.at("id").as_string();auto frame=json::to_numbers(c.at("input"));if(frame.size()!=32)throw std::runtime_error("Frame width");
  PerceptionEngine pe(98032);SourceConfig s;s.id="energy.source";s.name=s.id;s.kind="sensor";s.sensorId="energy.sensor";s.region={97984,32};s.ttlMs=(id=="ttl-expired"||id=="refreshed")?50:30000;pe.add_source(s);
  if(id!="never-fed")pe.update_sensor_value(s.sensorId,frame);
  if(id=="paused")pe.deactivate_source(s.id);if(id=="removed")pe.remove_source(s.id);
  if(id=="ttl-expired"||id=="refreshed")std::this_thread::sleep_for(std::chrono::milliseconds(80));
  if(id=="refreshed")pe.update_sensor_value(s.sensorId,frame);
  auto current=pe.get_source(s.id);auto assembled=pe.assemble_vector();Vector slice(assembled.begin()+97984,assembled.begin()+98016);
  bool active=current&&to_json(*current).at("active").as_bool();bool zero=std::all_of(slice.begin(),slice.end(),[](double x){return x==0;});
  Json::Array output{current?1:0,active?1:0,slice==frame?1:0,zero?1:0};
  if(c.object().count("bridgeClassifier")&&c.at("bridgeClassifier").as_bool()){
   auto machine=load_machine_from_json_string(raw,"test-only-pe-bridge");PerceptualSpaceRuntime re(98032);re.add_machine(machine);auto step=re.process_immediate(assembled);
   for(int i=3;i<16;i++)if(step.perceptualSpace.at(98016+i)!=0)throw std::runtime_error("Reserved classifier output");
   for(int i=0;i<3;i++)output.push_back(step.perceptualSpace.at(98016+i));
  }
  while(output.size()<16)output.push_back(0);rows.push_back(Json::Object{{"id",id},{"output",output}});
 }
 std::ofstream out(argv[3]);out<<json::stringify(Json::Object{{"voter","cpp"},{"cases",rows}});return 0;
}catch(const std::exception&e){std::cerr<<e.what();return 1;}}
