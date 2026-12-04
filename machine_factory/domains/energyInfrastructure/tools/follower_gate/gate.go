// Factory-only native observation gate; caller owns and authenticates ingress.
package main

import (
	"encoding/json"
	"github.com/jateeter/RealityEngine_GO/internal/engine"
	"github.com/jateeter/RealityEngine_GO/internal/pe"
	"reflect"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func values(v []float64) []any {
	r := make([]any, len(v))
	for i, x := range v {
		r[i] = x
	}
	return r
}
func normalized(v any) any {
	raw, err := json.Marshal(v)
	check(err)
	var out any
	check(json.Unmarshal(raw, &out))
	return out
}
func equal(a, b any) bool { return reflect.DeepEqual(normalized(a), normalized(b)) }
func bit(b bool) int {
	if b {
		return 1
	}
	return 0
}

type gate struct {
	p                               *pe.PE
	e                               *engine.Engine
	machine                         string
	epoch, revision                 string
	now                             func() int64
	ttl, lease, clock, seen, issued int64
	accepted                        []float64
	stamp                           any
	revoked                         bool
	owner                           func() bool
}

func (g *gate) tick() bool {
	if g.now != nil {
		g.clock = g.now()
	}
	if g.clock < 0 || (g.seen >= 0 && g.clock < g.seen) {
		g.issued = -1
		return false
	}
	g.seen = g.clock
	return true
}
func (g *gate) source() map[string]any {
	state := normalized(g.p.Sources()).(map[string]any)
	var found map[string]any
	for _, v := range state["sources"].([]any) {
		s := v.(map[string]any)
		region := s["region"].(map[string]any)
		if s["id"] == "energy.source" {
			found = s
			continue
		}
		overlap := region["offset"].(float64) < 98016 && 97984 < region["offset"].(float64)+region["length"].(float64)
		if s["sensorId"] == "energy.sensor" || (s["active"] == true && overlap) {
			return nil
		}
	}
	if found == nil {
		return nil
	}
	region := found["region"].(map[string]any)
	if found["type"] != "sensor" || found["sensorId"] != "energy.sensor" || region["offset"] != float64(97984) || region["length"] != float64(32) || found["ttlMs"] != float64(g.ttl) {
		return nil
	}
	return found
}
func (g *gate) fresh() bool {
	s := g.source()
	return g.issued >= 0 && g.clock >= g.issued && g.clock-g.issued < g.lease && s != nil && s["active"] == true && equal(s["lastUpdated"], g.stamp) && equal(s["lastValue"], g.accepted)
}
func (g *gate) revoke() { g.revoked = true; g.issued = -1 }
func (g *gate) ingest(epoch, revision string, frame []float64) bool {
	g.issued = -1
	if g.revoked || epoch != g.epoch || revision != g.revision || len(frame) != 32 {
		return false
	}
	for _, v := range frame {
		if v != 0 && v != 1 {
			return false
		}
	}
	if !g.tick() || g.source() == nil {
		return false
	}
	_, err := g.p.Sensor("energy.sensor", map[string]any{"values": values(frame)})
	check(err)
	s := g.source()
	if s == nil || s["active"] != true || s["lastUpdated"] == nil || !equal(s["lastValue"], frame) {
		return false
	}
	g.accepted = append([]float64{}, frame...)
	g.stamp = s["lastUpdated"]
	g.issued = g.clock
	return true
}
func (g *gate) consume(epoch, revision string, simulate func()) bool {
	if g.revoked || epoch != g.epoch || revision != g.revision || simulate == nil {
		return false
	}
	if !g.owner() {
		g.revoke()
		return false
	}
	if !g.tick() || !g.fresh() {
		g.issued = -1
		return false
	}
	assembled := g.p.State()["assembledVector"].([]float64)
	if !equal(assembled[97984:98016], g.accepted) {
		g.issued = -1
		return false
	}
	response, err := g.e.Perceive(map[string]any{"vector": values(assembled), "includePerceptualSpace": true, "includeMachineResults": true})
	check(err)
	g.p.EnergyTestOSRE(response["perceptualSpace"].([]float64), false)
	step := normalized(response).(map[string]any)
	r := step["machineResults"].(map[string]any)[g.machine].(map[string]any)
	eligible := append([]float64{0, 0, 1}, make([]float64, 13)...)
	if !equal(r["outputVector"], eligible) || !equal(r["mergedOutputVector"], eligible) {
		return false
	}
	if !g.tick() || !g.fresh() {
		g.issued = -1
		return false
	}
	if !g.owner() {
		g.revoke()
		return false
	}
	if !g.tick() || !g.fresh() {
		g.issued = -1
		return false
	}
	simulate()
	return true
}
func source(id, sensor string, ttl int64) map[string]any {
	return map[string]any{"id": id, "name": id, "type": "sensor", "sensorId": sensor, "active": false, "region": map[string]any{"offset": float64(97984), "length": float64(32)}, "ttlMs": float64(ttl)}
}
