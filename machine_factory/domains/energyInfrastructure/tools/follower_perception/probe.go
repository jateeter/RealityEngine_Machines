// Isolated native PE API calls; no listener or operating authority.
package main

import (
	"encoding/json"
	"github.com/jateeter/RealityEngine_GO/internal/engine"
	"github.com/jateeter/RealityEngine_GO/internal/pe"
	"os"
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
func bit(b bool) float64 {
	if b {
		return 1
	}
	return 0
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
			ID     string    `json:"id"`
			Input  []float64 `json:"input"`
			Bridge bool      `json:"bridgeClassifier"`
		} `json:"cases"`
	}
	check(json.Unmarshal(raw, &input))
	rows := []any{}
	for _, c := range input.Cases {
		if len(c.Input) != 32 {
			panic("frame width")
		}
		p := pe.New(98032, "")
		ttl := float64(30000)
		if c.ID == "ttl-expired" || c.ID == "refreshed" {
			ttl = 50
		}
		created, err := p.CreateSource(map[string]any{"id": "energy.source", "name": "energy.source", "type": "sensor", "sensorId": "energy.sensor", "active": false, "region": map[string]any{"offset": float64(97984), "length": float64(32)}, "ttlMs": ttl})
		check(err)
		id := created["source"].(map[string]any)["id"].(string)
		feed := func() { _, err := p.Sensor("energy.sensor", map[string]any{"values": values(c.Input)}); check(err) }
		if c.ID != "never-fed" {
			feed()
		}
		if c.ID == "paused" {
			_, err = p.UpdateSource(id, map[string]any{"active": false})
			check(err)
		}
		if c.ID == "removed" {
			_, err = p.DeleteSource(id)
			check(err)
		}
		if c.ID == "ttl-expired" || c.ID == "refreshed" {
			time.Sleep(80 * time.Millisecond)
		}
		if c.ID == "refreshed" {
			feed()
		}
		state := p.State()
		present, active := false, false
		for _, s := range state["sources"].([]any) {
			source := s.(map[string]any)
			if source["id"] == id {
				present = true
				active, _ = source["active"].(bool)
			}
		}
		assembled := state["assembledVector"].([]float64)
		same, zero := true, true
		for i, v := range assembled[97984:98016] {
			same = same && v == c.Input[i]
			zero = zero && v == 0
		}
		output := []float64{bit(present), bit(active), bit(same), bit(zero)}
		if c.Bridge {
			e, err := engine.New("", 98032)
			check(err)
			_, err = e.Add(machine)
			check(err)
			response, err := e.Perceive(map[string]any{"vector": values(assembled), "includePerceptualSpace": true})
			check(err)
			space := response["perceptualSpace"].([]float64)
			for _, v := range space[98019:98032] {
				if v != 0 {
					panic("reserved classifier output")
				}
			}
			output = append(output, space[98016:98019]...)
		}
		for len(output) < 16 {
			output = append(output, 0)
		}
		rows = append(rows, map[string]any{"id": c.ID, "output": output})
	}
	raw, err = json.Marshal(map[string]any{"follower": "go", "cases": rows})
	check(err)
	check(os.WriteFile(os.Args[3], raw, 0600))
}
