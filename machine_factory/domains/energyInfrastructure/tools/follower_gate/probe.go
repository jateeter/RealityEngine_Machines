// TEST_ONLY native gate fixtures.
package main

import (
	"encoding/json"
	"github.com/jateeter/RealityEngine_GO/internal/engine"
	"github.com/jateeter/RealityEngine_GO/internal/pe"
	"os"
	"time"
)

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
		realClock := len(id) > 5 && id[:5] == "real-"
		if realClock {
			lease = 1000
		}
		if id == "source-ttl-expired" {
			ttl = 50
			lease = 20
		}
		_, err = p.CreateSource(source("energy.source", "energy.sensor", ttl))
		check(err)
		callbacks := 0
		owners := 0
		owner := func() bool {
			owners++
			if id == "real-owner-delay" && owners == 2 {
				time.Sleep(1050 * time.Millisecond)
			}
			return id != "owner-denied" && (id != "owner-lost-at-use" || owners == 1)
		}
		g := &gate{p: p, e: e, machine: machineID, epoch: "epoch", revision: "revision", ttl: ttl, lease: lease, clock: 100, seen: -1, issued: -1, owner: owner}
		if realClock {
			start := time.Now()
			g.now = func() int64 { return time.Since(start).Milliseconds() }
		}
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
			g = &gate{p: p, e: e, machine: machineID, epoch: "epoch", revision: "revision", ttl: ttl, lease: lease, clock: 100, seen: -1, issued: -1, owner: owner}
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
		if id == "real-expired" || id == "real-fresh-recovery" {
			time.Sleep(1050 * time.Millisecond)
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
		if id == "real-fresh-recovery" {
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
