// TEST_ONLY pinned-mTLS native Go gate. No plant or operating authority.
package main

import (
	"crypto/sha256"
	"crypto/tls"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"github.com/jateeter/RealityEngine_GO/internal/engine"
	"github.com/jateeter/RealityEngine_GO/internal/lanetls"
	"github.com/jateeter/RealityEngine_GO/internal/pe"
	"io"
	"net"
	"os"
	"time"
)

func keys(m map[string]any, names ...string) bool {
	if len(m) != len(names) {
		return false
	}
	for _, s := range names {
		if _, ok := m[s]; !ok {
			return false
		}
	}
	return true
}
func main() {
	if len(os.Args) != 2 {
		panic("config required")
	}
	raw, err := os.ReadFile(os.Args[1])
	check(err)
	if len(raw) > 65536 {
		panic("config bound")
	}
	var cfg struct {
		Worker    string            `json:"worker"`
		Port      int               `json:"port"`
		Token     string            `json:"token"`
		Pin       string            `json:"serverPin"`
		Epoch     string            `json:"epoch"`
		Revision  string            `json:"revision"`
		Lease     int64             `json:"leaseMs"`
		Candidate string            `json:"candidate"`
		Material  map[string]string `json:"material"`
	}
	check(json.Unmarshal(raw, &cfg))
	if cfg.Worker != "go" || cfg.Lease < 1 || cfg.Lease > 1000 || len(cfg.Epoch) == 0 || len(cfg.Revision) != 64 {
		panic("scope")
	}
	material := lanetls.Material{Cert: cfg.Material["cert"], Key: cfg.Material["key"], CA: cfg.Material["ca"], CRL: cfg.Material["crl"]}
	tc, err := material.Client()
	check(err)
	tc.ServerName = "127.0.0.1"
	conn, err := tls.DialWithDialer(&net.Dialer{Timeout: 8 * time.Second}, "tcp", fmt.Sprintf("127.0.0.1:%d", cfg.Port), tc)
	check(err)
	defer conn.Close()
	state := conn.ConnectionState()
	if state.Version != tls.VersionTLS13 || (state.CipherSuite != tls.TLS_AES_256_GCM_SHA384 && state.CipherSuite != tls.TLS_CHACHA20_POLY1305_SHA256) {
		panic("TLS profile")
	}
	pin := sha256.Sum256(state.PeerCertificates[0].Raw)
	if hex.EncodeToString(pin[:]) != cfg.Pin {
		panic("server pin")
	}
	send := func(v any) {
		check(conn.SetDeadline(time.Now().Add(8 * time.Second)))
		b, err := json.Marshal(v)
		check(err)
		if len(b) < 2 || len(b) > 65536 {
			panic("frame bound")
		}
		var h [4]byte
		binary.BigEndian.PutUint32(h[:], uint32(len(b)))
		_, err = conn.Write(append(h[:], b...))
		check(err)
	}
	receive := func() map[string]any {
		check(conn.SetDeadline(time.Now().Add(8 * time.Second)))
		var h [4]byte
		_, err := io.ReadFull(conn, h[:])
		check(err)
		n := binary.BigEndian.Uint32(h[:])
		if n < 2 || n > 65536 {
			panic("frame bound")
		}
		b := make([]byte, n)
		_, err = io.ReadFull(conn, b)
		check(err)
		var m map[string]any
		check(json.Unmarshal(b, &m))
		return m
	}
	machine, err := os.ReadFile(cfg.Candidate)
	check(err)
	var doc map[string]any
	check(json.Unmarshal(machine, &doc))
	if doc["version"] != "1.0.0" || doc["machine"].(map[string]any)["id"] != "ENI_EXT_ObservationQualification" {
		panic("candidate identity")
	}
	e, err := engine.New("", 98032)
	check(err)
	_, err = e.Add(machine)
	check(err)
	p := pe.New(98032, "")
	_, err = p.CreateSource(source("energy.source", "energy.sensor", 30000))
	check(err)
	start := time.Now()
	observed, uncertainty, maxAge := int64(0), int64(0), int64(0)
	commandID, checks, callbacks := 0, 0, 0
	denied := false
	g := &gate{p: p, e: e, machine: "ENI_EXT_ObservationQualification", epoch: cfg.Epoch, revision: cfg.Revision, ttl: 30000, lease: cfg.Lease, seen: -1, issued: -1, now: func() int64 { return time.Since(start).Milliseconds() }}
	g.owner = func() bool {
		checks++
		if checks > 8 {
			panic("owner bound")
		}
		send(map[string]any{"kind": "OWNER_CHECK", "id": commandID, "check": checks})
		v := receive()
		active, ok := v["active"].(bool)
		if !keys(v, "kind", "id", "check", "active") || v["kind"] != "OWNER_VERDICT" || v["id"] != float64(commandID) || v["check"] != float64(checks) || !ok {
			panic("owner reply")
		}
		denied = denied || !active
		n := time.Now().UnixMilli()
		return active && observed > 0 && n >= observed && n-observed+uncertainty <= maxAge
	}
	send(map[string]any{"kind": "HELLO", "worker": "go", "token": cfg.Token, "epoch": cfg.Epoch, "revision": cfg.Revision, "leaseMs": cfg.Lease})
	ready := receive()
	if !keys(ready, "kind") || ready["kind"] != "READY" {
		panic("ready")
	}
	for {
		m := receive()
		id, ok := m["id"].(float64)
		if !ok || id != float64(commandID+1) {
			panic("sequence")
		}
		commandID++
		checks = 0
		denied = false
		ingested, invoked := false, false
		reason := "SOURCE_OR_LEASE_INVALID"
		kind, _ := m["kind"].(string)
		consume := func() bool { return observed > 0 && g.consume(cfg.Epoch, cfg.Revision, func() { callbacks++ }) }
		switch kind {
		case "REVOKE":
			if !keys(m, "kind", "id") {
				panic("revoke fields")
			}
			g.revoke()
			reason = "WRITER_REVISION_OR_CALLBACK_DENIED"
		case "DELIVER":
			if !keys(m, "kind", "id", "frame", "observedAtMs", "uncertaintyMs", "maxAgeMs") {
				panic("delivery fields")
			}
			whole := func(k string) int64 {
				v, ok := m[k].(float64)
				if !ok || v != float64(int64(v)) {
					panic("integer")
				}
				return int64(v)
			}
			observed = whole("observedAtMs")
			uncertainty = whole("uncertaintyMs")
			maxAge = whole("maxAgeMs")
			n := time.Now().UnixMilli()
			if g.revoked || observed <= 0 || observed > n || uncertainty < 0 || uncertainty > 100 || maxAge < 1 || maxAge > 3600000 || n-observed+uncertainty+cfg.Lease > maxAge {
				g.revoke()
				reason = "SAMPLE_TOO_OLD_FOR_LEASE"
			} else {
				data, ok := m["frame"].([]any)
				if !ok {
					panic("frame")
				}
				frame := make([]float64, len(data))
				for i, v := range data {
					f, ok := v.(float64)
					if !ok {
						panic("number")
					}
					frame[i] = f
				}
				ingested = g.ingest(cfg.Epoch, cfg.Revision, frame)
				if !ingested {
					g.revoke()
					reason = "NATIVE_INGRESS_REFUSED"
				} else {
					invoked = consume()
					reason = "CURRENT_FRAME_NOT_ELIGIBLE"
					if denied {
						reason = "OWNER_OR_SAMPLE_INVALID_AT_USE"
					}
				}
			}
		case "ATTEMPT":
			if !keys(m, "kind", "id") {
				panic("attempt fields")
			}
			invoked = consume()
			if denied {
				reason = "OWNER_INVALID_AT_USE"
			} else if g.revoked {
				reason = "WRITER_REVISION_OR_CALLBACK_DENIED"
			}
		default:
			panic("command kind")
		}
		if invoked {
			reason = "LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION"
		}
		result := map[string]any{"ingested": ingested, "simulationInvoked": invoked, "reason": reason, "simulationCallbacks": callbacks, "nativePeCoreSourceRegistered": true, "acceptedDomainSourceActivationPerformed": false, "controlAction": "DENY", "behavioralCasesRun": 0}
		send(map[string]any{"kind": "RESULT", "id": commandID, "result": result})
	}
}
