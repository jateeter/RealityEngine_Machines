#pragma once
// Project-local, single-owner RE/PE simulation gate. Not an operating grant.
#include "reality/reality.hpp"
#include <algorithm>
#include <cmath>
#include <chrono>
#include <functional>
#include <optional>
#include <stdexcept>
#include <string>

namespace energy {
struct ObservationBinding {
  std::string sourceId, sensorId, writerEpoch, configurationRevision, machineId;
  reality::RegionMapping input;
  long sourceTTLms;
};
struct SimulationDecision { bool invoked; std::string reason; };

class ObservationValidityGate {
  reality::PerceptionEngine& pe_;
  reality::PerceptualSpaceRuntime& re_;
  const ObservationBinding binding_;
  const long leaseMs_;
  const std::function<long long()> monotonicMs_;
  std::optional<long long> seenClock_, issued_, sourceStamp_;
  reality::Vector accepted_;
  bool revoked_ = false;

  bool clock(long long& now) {
    now = monotonicMs_();
    if (now < 0 || (seenClock_ && now < *seenClock_)) { issued_.reset(); return false; }
    seenClock_ = now;
    return true;
  }
  std::optional<reality::SourceConfig> source() const {
    auto current = pe_.get_source(binding_.sourceId);
    if (!current || current->kind != "sensor" || current->sensorId != binding_.sensorId ||
        current->region.offset != binding_.input.offset || current->region.length != binding_.input.length ||
        current->ttlMs != binding_.sourceTTLms) return std::nullopt;
    for (const auto& other : pe_.get_sources()) {
      if (other.id == binding_.sourceId) continue;
      const bool overlap = static_cast<long long>(other.region.offset) < static_cast<long long>(binding_.input.offset)+binding_.input.length &&
        static_cast<long long>(binding_.input.offset) < static_cast<long long>(other.region.offset)+other.region.length;
      if ((other.kind == "sensor" && other.sensorId == binding_.sensorId) || (other.active && overlap)) return std::nullopt;
    }
    return current;
  }
  bool fresh(long long now) const {
    if (!issued_ || now < *issued_ || now-*issued_ >= leaseMs_) return false;
    auto current = source();
    return current && reality::to_json(*current).at("active").as_bool() &&
      current->lastUpdated == sourceStamp_ && current->lastValue == accepted_;
  }
public:
  // Caller must own/synchronize both native cores and authenticate ingress before
  // invoking this local API. Epoch matching is not network authentication.
  ObservationValidityGate(reality::PerceptionEngine& pe, reality::PerceptualSpaceRuntime& re,
      ObservationBinding binding, long leaseMs, std::function<long long()> monotonicMs = [] { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); })
    : pe_(pe), re_(re), binding_(std::move(binding)), leaseMs_(leaseMs), monotonicMs_(std::move(monotonicMs)) {
    if (binding_.sourceId.empty() || binding_.sensorId.empty() || binding_.writerEpoch.empty() ||
        binding_.configurationRevision.empty() || binding_.machineId.empty() || binding_.input.offset < 0 ||
        binding_.input.length != 32 || binding_.sourceTTLms <= 0 || leaseMs <= 0 ||
        leaseMs > binding_.sourceTTLms || leaseMs > 3600000 || !monotonicMs_)
      throw std::invalid_argument("Invalid observation gate binding");
  }
  ObservationValidityGate(const ObservationValidityGate&) = delete;
  ObservationValidityGate& operator=(const ObservationValidityGate&) = delete;

  bool ingest(const std::string& epoch, const std::string& revision, const reality::Vector& frame) {
    issued_.reset();
    long long now;
    if (revoked_ || epoch != binding_.writerEpoch || revision != binding_.configurationRevision ||
        frame.size() != 32 || !clock(now) || !source() ||
        !std::all_of(frame.begin(),frame.end(),[](double x){return std::isfinite(x) && (x==0.0 || x==1.0);})) return false;
    if (!pe_.update_sensor_value(binding_.sensorId,frame)) return false;
    auto current = source();
    if (!current || !current->lastUpdated || current->lastValue != frame ||
        !reality::to_json(*current).at("active").as_bool()) return false;
    accepted_ = frame; sourceStamp_ = current->lastUpdated; issued_ = now;
    return true;
  }
  void revoke() { revoked_ = true; issued_.reset(); }
  bool validAfterOwnerCheck() {
    long long now;
    if (revoked_ || !clock(now) || !fresh(now)) { issued_.reset(); return false; }
    return true;
  }

  SimulationDecision consumeSimulation(const std::string& epoch, const std::string& revision,
      const std::function<void()>& simulate) {
    if (revoked_ || epoch != binding_.writerEpoch || revision != binding_.configurationRevision || !simulate)
      return {false,"WRITER_REVISION_OR_CALLBACK_DENIED"};
    long long now;
    if (!clock(now) || !fresh(now)) { issued_.reset(); return {false,"SOURCE_OR_LEASE_INVALID"}; }
    const auto assembled = pe_.assemble_vector();
    const auto offset = static_cast<size_t>(binding_.input.offset);
    if (offset+32 > assembled.size() || !std::equal(accepted_.begin(),accepted_.end(),assembled.begin()+offset)) {
      issued_.reset(); return {false,"INPUT_COMPOSITION_CHANGED"};
    }
    // Re-evaluate the actual current frame instead of accepting a caller's cached verdict.
    auto step = re_.process_immediate(assembled);
    pe_.update_from_perceptual_space(step.perceptualSpace);
    auto found = step.machineResults.find(binding_.machineId);
    const reality::Vector eligible={0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0};
    if (found == step.machineResults.end() || !found->second.transitionResult.machineOutput ||
        found->second.transitionResult.machineOutput->vector != eligible ||
        !found->second.mergedOutputVector || *found->second.mergedOutputVector != eligible)
      return {false,"CURRENT_FRAME_NOT_ELIGIBLE"};
    if (!clock(now) || !fresh(now)) { issued_.reset(); return {false,"VALIDITY_LOST_DURING_EVALUATION"}; }
    simulate();
    return {true,"LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION"};
  }
};
} // namespace energy
