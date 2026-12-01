from copy import deepcopy
import unittest
from run_cpp_observation_candidate import source_inventory,validate_report

def fixture():
    return {'result':'PASS','nativeFixturesPassed':97,'requiredDimension':98032,'inputOffset':97984,'outputOffset':98016,'nativeCoreExecuted':True,'httpServerStarted':False,'peServiceSourceRegistrationPerformed':False,'acceptedDomainSourceActivationPerformed':False,'nativePeCoreSourceRegistrationPerformed':True,'nativePeCoreSensorIngressPerformed':True,'nativePeSensorTTLms':250,'expiredSensorReportedInactive':True,'expiredInputZeroed':True,'expiredOutputRetainedEligible':True,'expiredEmittedNewOutput':False,'deactivatedInputRetainedEligible':True,'deactivatedEmittedNewOutput':True,'removedInputRetainedEligible':True,'removedEmittedNewOutput':True,'freshIngressRecoveredDataClassification':True,'operationalLeaseEnforcementImplemented':False,'nativeSimulationValidityGateImplemented':True,'nativeSimulationGateScenariosPassed':25,'simulationCallbacksInvoked':2,'simulationCallbacksOnDenial':0,'operatingCommandGatewayImplemented':False,'activationAllowed':False,'controlAction':'DENY','behavioralCasesRun':0,'unmatchedEmittedNewOutput':False,'explicitHoldReplacedEligible':True,'explicitUnknownReplacedHold':True,'eligibleClassificationRestored':True,'repeatedEligibleEmittedNewOutput':True,'zeroSeedOnUnmatched':[0]*16,'priorEligibleOutputRetained':True,'priorOutputSeedOnUnmatched':[0,0,1]+[0]*13}
class NativeProbeBoundaryTests(unittest.TestCase):
    def test_inventory_names_only_native_sources(self):
        self.assertEqual(source_inventory('SRC := src/reality.cpp src/instance_clock.cpp\n'),['src/reality.cpp','src/instance_clock.cpp'])
    def test_inventory_rejects_missing_outside_and_commands(self):
        for text in ['', 'SRC := ../private.cpp','SRC := /tmp/other.cpp','SRC := src/reality.cpp;echo','SRC := $(shell unexpected)','SRC := src/reality.o']:
            with self.subTest(text=text),self.assertRaises(ValueError):source_inventory(text)
    def test_actual_retention_finding_is_not_activation_authority(self):
        report=fixture();validate_report(report);self.assertTrue(report['priorEligibleOutputRetained']);self.assertFalse(report['activationAllowed'])
    def test_no_result_or_scope_promotion(self):
        for key,value in [('result','FAIL'),('nativeFixturesPassed',96),('requiredDimension',32),('nativeCoreExecuted',False),('httpServerStarted',True),('peServiceSourceRegistrationPerformed',True),('acceptedDomainSourceActivationPerformed',True),('nativePeCoreSensorIngressPerformed',False),('operationalLeaseEnforcementImplemented',True),('activationAllowed',True),('behavioralCasesRun',43),('controlAction','ALLOW'),('explicitUnknownReplacedHold',False),('repeatedEligibleEmittedNewOutput',False)]:
            report=fixture();report[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_report(report)
    def test_retention_flag_must_match_actual_output(self):
        report=fixture();report['priorOutputSeedOnUnmatched']=[0]*16
        with self.assertRaises(ValueError):validate_report(report)
        report['priorEligibleOutputRetained']=False;validate_report(report)
    def test_zero_seed_or_invalid_match_cannot_be_hidden(self):
        for key,value in [('zeroSeedOnUnmatched',[0,0,1]+[0]*13),('unmatchedEmittedNewOutput',True)]:
            report=fixture();report[key]=value
            with self.assertRaises(ValueError):validate_report(report)

    def test_native_pe_findings_cannot_be_promoted_or_hidden(self):
        for key,value in [('nativePeSensorTTLms',0),('expiredInputZeroed',False),('expiredEmittedNewOutput',True),('deactivatedEmittedNewOutput',False),('removedInputRetainedEligible',False),('freshIngressRecoveredDataClassification',False)]:
            report=fixture();report[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_report(report)

    def test_gate_cannot_claim_operating_authority_or_hide_denied_calls(self):
        for key,value in [('nativeSimulationValidityGateImplemented',False),('nativeSimulationGateScenariosPassed',24),('simulationCallbacksOnDenial',1),('operatingCommandGatewayImplemented',True)]:
            report=fixture();report[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_report(report)
