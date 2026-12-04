// Native engine in process; no listener, peer, lease or operating authority.
package main

import (
	"encoding/json"
	"fmt"
	"github.com/jateeter/RealityEngine_GO/internal/engine"
	"os"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func main() {
	if len(os.Args) != 4 {
		panic("candidate, cases and result paths required")
	}
	machine, err := os.ReadFile(os.Args[1])
	check(err)
	raw, err := os.ReadFile(os.Args[2])
	check(err)
	var input struct {
		Cases []struct {
			ID    string    `json:"id"`
			Input []float64 `json:"input"`
			Seed  []float64 `json:"seedOutput"`
		} `json:"cases"`
	}
	check(json.Unmarshal(raw, &input))
	results := []any{}
	for _, c := range input.Cases {
		e, err := engine.New("", 98032)
		check(err)
		_, err = e.Add(machine)
		check(err)
		if len(c.Input) != 32 || len(c.Seed) != 16 {
			panic("probe dimensions")
		}
		frame := make([]any, 98032)
		for i := range frame {
			frame[i] = float64(0)
		}
		for i, v := range c.Input {
			frame[97984+i] = v
		}
		for i, v := range c.Seed {
			frame[98016+i] = v
		}
		response, err := e.Perceive(map[string]any{"vector": frame, "includePerceptualSpace": true})
		check(err)
		space, ok := response["perceptualSpace"].([]float64)
		if !ok || len(space) != 98032 {
			panic(fmt.Sprintf("native space shape: %T", response["perceptualSpace"]))
		}
		output := append([]float64{}, space[98016:98032]...)
		results = append(results, map[string]any{"id": c.ID, "output": output})
	}
	raw, err = json.Marshal(map[string]any{"follower": "go", "cases": results})
	check(err)
	check(os.WriteFile(os.Args[3], raw, 0600))
}
