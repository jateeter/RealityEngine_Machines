// Native PE/RE cores under a project-local TEST_ONLY validity gate. No authority or listener.
package main

import (
	"encoding/json"
	"github.com/jateeter/RealityEngine_GO/internal/engine"
	"github.com/jateeter/RealityEngine_GO/internal/pe"
	"os"
	"reflect"
	"time"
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
	ttl, lease, clock, seen, issued int64
	accepted                        []float64
	stamp                           any
	revoked                         bool
	owner                           func() bool
}

func (g *gate) tick() bool {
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
	if g.revoked || epoch != "epoch" || revision != "revision" || len(frame) != 32 {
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
	if g.revoked || epoch != "epoch" || revision != "revision" || simulate == nil {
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
func main() {
	if len(os.Args) != 4 {
		panic("paths required")
	}
	machine, err := os.ReadFile(os.Args[1])
	check(err)
	raw, err := os.ReadFile(os.Args[2])
	check(err)
	var input struct {
		Cases []struct {
			ID       string    `json:"id"`
			Scenario string    `json:"scenario"`
			Input    []float64 `json:"input"`
			Held     []float64 `json:"held"`
		} `json:"cases"`
	}
	check(json.Unmarshal(raw, &input))
	rows := []any{}
	for _, c := range input.Cases {
		id := c.ID
		if c.Scenario != "" {
			id = c.Scenario
		}
		frame := append([]float64{}, c.Input...)
		if len(frame) != 32 || len(c.Held) != 32 {
			panic("fixture dimensions")
		}
		p := pe.New(98032, "")
		e, err := engine.New("", 98032)
		check(err)
		_, err = e.Add(machine)
		check(err)
		var doc map[string]any
		check(json.Unmarshal(machine, &doc))
		machineID := doc["machine"].(map[string]any)["id"].(string)
		ttl, lease := int64(30000), int64(100)
		if id == "source-ttl-expired" {
			ttl = 50
			lease = 20
		}
		_, err = p.CreateSource(source("energy.source", "energy.sensor", ttl))
		check(err)
		callbacks := 0
		owners := 0
		owner := func() bool { owners++; return id != "owner-denied" && (id != "owner-lost-at-use" || owners == 1) }
		g := &gate{p: p, e: e, machine: machineID, ttl: ttl, lease: lease, clock: 100, seen: -1, issued: -1, owner: owner}
		if id == "revoked" {
			g.revoke()
		}
		if id == "short-frame" {
			frame = frame[:31]
		}
		if id == "nonbinary" {
			frame[17] = 0.5
		}
		epoch, revision := "epoch", "revision"
		if id == "wrong-epoch" {
			epoch = "wrong"
		}
		if id == "wrong-revision" {
			revision = "wrong"
		}
		ingested := id != "never-fed" && g.ingest(epoch, revision, frame)
		if id == "zero-after-eligible" {
			if !g.consume("epoch", "revision", func() { callbacks++ }) {
				panic("eligible warmup")
			}
			frame = make([]float64, 32)
			ingested = g.ingest("epoch", "revision", frame)
		}
		if id == "lease-expired" || id == "fresh-after-expiry" {
			g.clock = 200
		}
		if id == "clock-regressed" {
			g.clock = 99
		}
		if id == "paused" {
			_, err = p.UpdateSource("energy.source", map[string]any{"active": false})
			check(err)
		}
		if id == "removed" {
			_, err = p.DeleteSource("energy.source")
			check(err)
		}
		if id == "value-mutated" {
			_, err = p.Sensor("energy.sensor", map[string]any{"values": values(c.Held)})
			check(err)
		}
		if id == "sensor-alias" || id == "active-overlap" {
			sensor := "energy.sensor"
			if id == "active-overlap" {
				sensor = "other.sensor"
			}
			_, err = p.CreateSource(source("other", sensor, ttl))
			check(err)
			if id == "active-overlap" {
				_, err = p.Sensor(sensor, map[string]any{"values": values(c.Held)})
				check(err)
			}
		}
		if id == "composition-mutated" {
			seed := make([]float64, 98032)
			seed[98001] = 1
			p.EnergyTestOSRE(seed, true)
		}
		if id == "restarted" {
			g = &gate{p: p, e: e, machine: machineID, ttl: ttl, lease: lease, clock: 100, seen: -1, issued: -1, owner: owner}
		}
		if id == "bad-ingress-clears-lease" {
			ingested = g.ingest("wrong", "revision", frame)
		}
		if id == "revoked-cannot-reingest" {
			g.revoke()
			ingested = g.ingest("epoch", "revision", frame)
		}
		if id == "source-ttl-expired" {
			time.Sleep(80 * time.Millisecond)
		}
		first := g.consume("epoch", "revision", func() { callbacks++ })
		second := false
		if id == "repeat-live" {
			second = g.consume("epoch", "revision", func() { callbacks++ })
		}
		if id == "fresh-after-expiry" {
			g.clock = 201
			g.ingest("epoch", "revision", frame)
			second = g.consume("epoch", "revision", func() { callbacks++ })
		}
		expectedCallbacks := bit(first) + bit(second)
		if id == "zero-after-eligible" {
			expectedCallbacks++
		}
		if callbacks != expectedCallbacks {
			panic("callback accounting")
		}
		output := make([]int, 16)
		output[0] = bit(ingested)
		output[1] = bit(first)
		output[2] = bit(second)
		rows = append(rows, map[string]any{"id": c.ID, "output": output})
	}
	raw, err = json.Marshal(map[string]any{"follower": "go", "cases": rows})
	check(err)
	check(os.WriteFile(os.Args[3], raw, 0600))
}
