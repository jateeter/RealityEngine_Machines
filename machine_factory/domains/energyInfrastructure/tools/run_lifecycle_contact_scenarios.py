#!/usr/bin/env python3
"""Actual local TEST_ONLY lifecycle/contact/relay join; not full AC01-AC05."""
import argparse
from decimal import Decimal
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from durable_protection import DurableProtection
from microgrid_lifecycle import MicrogridLifecycle
from simulated_pcc_breaker import SimulatedPccBreaker

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


class LifecycleContactScenario:
    def __init__(self, directory, name):
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700)
        self.controller = MicrogridLifecycle()
        self.breaker = SimulatedPccBreaker()
        self.binding = digest({'scenario': name, 'modelSHA256': self.breaker.pin})
        self.relay = DurableProtection.create(self.directory/'relay',self.binding)
        self.rows = []
        self.sequence = 0

    def restart_relay(self):
        self.relay = DurableProtection(self.directory/'relay', self.binding)

    def tick(self, now, request='OBSERVE', *, grid=True, permission=True, frequency='60',
             voltage='230', phase='0', network=True, ai=True, quality='GOOD', fault=None):
        self.sequence += 1
        raw = {'observedAtMs':now,'quality':quality,'voltageV':voltage,'frequencyHz':frequency,
               'storedEnergyKWh':'5','storagePowerKw':'0','pccImportKw':'2',
               'controllerAvailable':True,'communicationsAvailable':network}
        token=digest(raw)
        protection=self.relay.evaluate({**raw,'stateSHA256':token},
            {'id':'lifecycle-observation-'+str(self.sequence),'storagePowerKw':'0','expectedStateSHA256':token},now)
        parameters=self.controller.envelope['parameters']
        # A separate simulated coil interlock is checked at contact completion as
        # well as intent time. This is a project fixture, not an engineered device.
        permit=(protection['state']=='HEALTHY' and quality=='GOOD' and grid and permission
                and abs(Decimal(phase))<=Decimal(parameters['maxPhaseAngleDeg']['value']))
        before=self.breaker.advance(now,trip=protection['tripLatched'],close_permitted=permit,fault=fault)
        sample={'sequence':self.sequence,'observedAtMs':now,'clockUncertaintyMs':0,'quality':quality,
                'breaker':before['position'],'gridAvailable':grid,'gridFormingReady':True,
                'storedEnergyKWh':'5','voltageV':voltage,'frequencyHz':frequency,'phaseAngleDeg':phase,
                'frequencyDeltaHz':'0','voltageDeltaV':'0','criticalServiceKw':'2',
                'localControllerAvailable':True,'protectionTripped':protection['tripLatched'],
                'aiAvailable':ai,'networkAvailable':network,'utilityPermission':permission}
        outcome=self.controller.advance(sample,now,request)
        after=self.breaker.command(outcome['breakerIntent'],now)
        row={'simulationAtMs':now,'stimulus':{'request':request,'gridAvailable':grid,'utilityPermission':permission,
             'frequencyHz':frequency,'voltageV':voltage,'phaseAngleDeg':phase,'networkAvailable':network,
             'aiAvailable':ai,'quality':quality,'fault':fault},'relay':protection,
             'contactBeforeIntent':before,'lifecycle':outcome,'contactAfterIntent':after}
        self.rows.append(row)
        return row

    def connect(self):
        for now in range(100,1300,100):
            self.tick(now,'REQUEST_RECONNECT' if now==100 else 'OBSERVE')

    def save(self):
        path=self.directory/'trace.json'
        path.write_text(json.dumps(self.rows,indent=2)+'\n');path.chmod(0o600)
        return hashlib.sha256(path.read_bytes()).hexdigest()


def run(output):
    output=Path(output)
    if output.exists():raise ValueError('New private output directory required')
    if output.resolve().is_relative_to(ROOT.resolve()):raise ValueError('Raw evidence must be outside the domain package')
    output.mkdir(mode=0o700)
    summaries=[]
    for name in ['planned-island','outage-without-ai-network','trip-without-ai-network',
                 'stuck-closed','stuck-open','revoked-close-permission','phase-loss-during-close','unsupported-black-start']:
        scenario=LifecycleContactScenario(output/name,name)
        checks={}
        try:
            if name in {'revoked-close-permission','phase-loss-during-close'}:
                for now in range(100,1200,100):scenario.tick(now,'REQUEST_RECONNECT' if now==100 else 'OBSERVE')
                r=scenario.tick(1200,permission=name!='revoked-close-permission',phase='11' if name=='phase-loss-during-close' else '0')
                checks={'neverClosed':all(x['contactBeforeIntent']['position']=='OPEN' for x in scenario.rows),
                        'notConnected':r['lifecycle']['mode']!='CONNECTED','openReadback':r['contactAfterIntent']['position']=='OPEN'}
            elif name=='stuck-open':
                for now in range(100,1900,100):scenario.tick(now,'REQUEST_RECONNECT' if now==100 else 'OBSERVE',fault='STUCK_OPEN')
                checks={'neverClosed':all(x['contactBeforeIntent']['position']=='OPEN' for x in scenario.rows),
                        'neverConnected':all(x['lifecycle']['mode']!='CONNECTED' for x in scenario.rows)}
            elif name=='unsupported-black-start':
                r=scenario.tick(100,'REQUEST_BLACK_START',grid=False)
                checks={'unsupported':r['lifecycle']['blackStartSupported'] is False,
                        'noCloseIntent':r['lifecycle']['breakerIntent']=='OPEN','openContact':r['contactAfterIntent']['position']=='OPEN'}
            else:
                scenario.connect()
                checks['connectedAfterContactReadback']=scenario.rows[-1]['lifecycle']['mode']=='CONNECTED'
                checks['intentPrecedesContact']=scenario.rows[-2]['contactAfterIntent']['position']=='OPEN' and scenario.rows[-2]['lifecycle']['mode']=='CLOSING'
                if name=='planned-island':
                    r=scenario.tick(1300,'REQUEST_ISLAND');checks['awaitsOpen']=r['lifecycle']['mode']=='OPENING' and r['contactAfterIntent']['position']=='CLOSED'
                    r=scenario.tick(1400);checks['islandAfterOpen']=r['lifecycle']['mode']=='ISLANDED' and r['contactBeforeIntent']['position']=='OPEN'
                elif name=='outage-without-ai-network':
                    scenario.tick(1300,grid=False,network=False,ai=False)
                    r=scenario.tick(1400,grid=False,network=False,ai=False)
                    checks['localOutageTransition']=r['lifecycle']['mode']=='ISLANDED' and r['contactBeforeIntent']['position']=='OPEN'
                elif name=='trip-without-ai-network':
                    r=scenario.tick(1300,frequency='61',network=False,ai=False)
                    checks['independentTrip']=r['relay']['tripLatched'] and r['lifecycle']['mode']=='TRIPPED'
                    checks['separateContactTiming']=r['contactAfterIntent']['position']=='CLOSED' and r['contactAfterIntent']['effectiveIsolation']=='OPEN'
                    scenario.restart_relay();r=scenario.tick(1400,network=False,ai=False)
                    checks['durableTripSurvivesRestart']=r['relay']['tripLatched'] and r['lifecycle']['mode']=='TRIPPED' and r['contactBeforeIntent']['position']=='OPEN'
                else:
                    scenario.tick(1300,'REQUEST_ISLAND',fault='STUCK_CLOSED')
                    r=scenario.tick(1400,fault='STUCK_CLOSED')
                    checks['noFalseIsland']=r['lifecycle']['mode']=='OPENING' and r['contactBeforeIntent']['position']=='CLOSED'
        finally:
            trace_sha=scenario.save()
        summaries.append({'scenario':name,'checks':checks,'result':'PASS' if checks and all(checks.values()) else 'FAIL','traceSHA256':trace_sha})
    sources=['run_lifecycle_contact_scenarios.py','simulated_pcc_breaker.py','microgrid_lifecycle.py','durable_protection.py','independent_protection.py','durable_storage.py','command_intent_store.py']
    result={'kind':'ACTUAL_TEST_ONLY_LIFECYCLE_CONTACT_RELAY_JOIN','result':'PASS' if all(r['result']=='PASS' for r in summaries) else 'FAIL',
            'scenarios':summaries,'sourceSHA256':{name:hashlib.sha256((ROOT/'tools'/name).read_bytes()).hexdigest() for name in sources},
            'profileSHA256':{name:hashlib.sha256((ROOT/'assets'/name).read_bytes()).hexdigest() for name in ['generic-pcc-breaker-model.json','generic-lifecycle-envelope.json','generic-protection-profile.json']},
            'limits':['Discrete event timing, no electrical transient solver','Electrical sensing and critical service are scripted scenario assertions','Ideal protective series-contact model; no physical trip timing qualification','Local software composition only, no authenticated network peer or engine join','Engineering and independent review pending'],
            'runtime':{'python':sys.version,'sqlite':sqlite3.sqlite_version},
            'durableProtectionIntegratedInThisHarness':True,'oracleReview':'PENDING_INDEPENDENT_REVIEW',
            'fullAcceptanceCasesRun':0,'domainAdmission':False,'physicalOperationPerformed':False,'controlAction':'DENY'}
    (output/'report.json').write_text(json.dumps(result,indent=2)+'\n');(output/'report.json').chmod(0o600)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    report=run(args.output);print(json.dumps(report,indent=2));raise SystemExit(0 if report['result']=='PASS' else 1)
