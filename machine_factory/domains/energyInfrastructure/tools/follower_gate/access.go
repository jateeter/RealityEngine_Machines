// TEST_ONLY access shim copied into a private build; no native algorithms replaced.
package pe

func (p *PE) EnergyTestOSRE(vector []float64, mutate bool) {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.persistent = append([]float64{}, vector...)
	if mutate {
		p.osreFold = map[int64][2]string{98001: {"test-only", "or"}}
	}
}
