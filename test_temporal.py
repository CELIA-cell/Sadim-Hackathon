"""Regression checks for online replay and episode decisions. Run after temporal.py."""
import json
import unittest
import numpy as np
import pandas as pd
from temporal import MODEL, OUT, TARGETS, assess, application, prepare, protocol_options, triage


class TemporalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads(MODEL.read_text())
        cls.df = prepare(pd.read_csv(OUT/"cleaned.csv.gz",nrows=300))

    def test_future_cannot_change_past(self):
        prefix = application(self.df.iloc[:99],self.model)
        extended = application(self.df,self.model).iloc[:99]
        pd.testing.assert_frame_equal(prefix,extended,rtol=1e-9,atol=1e-9)

    def test_current_biometrics_hidden_from_prediction(self):
        df = self.df.iloc[:99].copy()
        observed = application(df,self.model)
        df.loc[98,TARGETS] = np.nan
        blind = application(df,self.model)
        np.testing.assert_allclose(observed.filter(like="expected_").iloc[-1],blind.filter(like="expected_").iloc[-1])
        self.assertEqual(blind.triage.iloc[-1],"Insufficient")

    def test_episode_survives_missing_measure_and_recovers(self):
        scores = np.array([0,4,4,4,np.nan,1,0,0,0,0,0,0])
        drivers = np.full((len(scores),9),3.)
        levels,ids = triage(scores,drivers,np.repeat("A",len(scores)),np.arange(len(scores))*300,1.,np.full(len(scores),1.2))
        self.assertEqual(levels.tolist(),[0,1,1,2,-1,2,2,1,1,1,1,0])
        self.assertEqual(len(set(ids[1:-1])),1)

    def test_offline_injected_drift_requests_one_priority_packet(self):
        nominal = application(self.df,self.model)
        injected = self.df.copy()
        for k in TARGETS:
            injected[k] = nominal["expected_"+k]
        injected.loc[120:179,"heart_rate_bpm"] += 30
        injected.loc[120:179,"hrv_rmssd_ms"] -= 25
        injected.loc[120:179,"core_temp_c"] += .8
        replay = application(injected,self.model)
        window = replay.iloc[120:180]
        self.assertTrue(window.triage.eq("Critical").any())
        self.assertEqual(window.priority_packet_requested.sum(),1)
        self.assertTrue(window.scenario_probability_48h.notna().all())

    def test_replay_is_independent_of_other_crew_and_row_order(self):
        one = self.df.copy()
        other = one.copy()
        other["crew_id"] = "AST-02"
        combined = pd.concat([other,one]).sample(frac=1, random_state=3)
        alone = assess(other, model=self.model)
        batch = assess(combined, model=self.model)
        pd.testing.assert_frame_equal(alone,batch[batch.crew_id.eq("AST-02")].reset_index(drop=True),
                                      rtol=1e-9,atol=1e-9)

    def test_unknown_or_invalid_observations_abstain(self):
        df = self.df.iloc[:50].copy()
        df["co2_ppm"] = df.co2_ppm.astype(float)
        df.loc[20:25,"co2_ppm"] = np.inf
        df.loc[30:35,"lighting_mode"] = "UNKNOWN"
        out = assess(df, model=self.model)
        rows = list(range(20,26))+list(range(30,36))
        self.assertTrue(out.triage.iloc[rows].eq("Insufficient").all())
        self.assertTrue(out.new_scenario_within_48h.iloc[rows].isna().all())
        self.assertFalse(out.priority_packet_requested.iloc[rows].any())

    def test_reject_ambiguous_keys_and_inventory(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            assess(pd.concat([self.df,self.df]),model=self.model)
        with self.assertRaisesRegex(ValueError,"Inventory"):
            assess(self.df,inventory={"stock":float("nan")},model=self.model)

    def test_long_loss_of_measurements_requires_fresh_escalation(self):
        scores = np.array([4.]*5+[np.nan]*10+[1.,1.])
        levels,_ = triage(scores,np.full((len(scores),9),3.),np.repeat("A",len(scores)),
                          np.arange(len(scores))*300,1.,np.full(len(scores),1.2))
        self.assertEqual(levels[4],2)
        self.assertEqual(levels[-2:].tolist(),[1,1])

    def test_reference_rejects_excluded_periods_and_temporal_overlap(self):
        from mission_reference import calibrate
        df=self.df.copy()
        df["baseline_eligible"]=False
        with self.assertRaisesRegex(ValueError,"eligible"):
            calibrate(df,self.model)
        prior=dict(self.model,mission_reference_end=str(df.timestamp.max()))
        with self.assertRaisesRegex(ValueError,"cutoff"):
            assess(df,model=prior)

    def test_inventory_at_decision(self):
        out = pd.DataFrame(dict(triage=["Critical"],driver_1=["ambient_radiation_usv_hr"],
                                signed_evidence_1=[3.],driver_2=["heart_rate_bpm"],signed_evidence_2=[1.]))
        protocol_options(out,self.model,{"radioprotectant_doses":0})
        self.assertEqual(out.protocol_status[0],"insufficient_stock")
        self.assertEqual(out.simulated_protocol_option[0],"")
        protocol_options(out,self.model,{"radioprotectant_doses":1})
        self.assertEqual(out.simulated_protocol_option[0],"CM-04")


if __name__=="__main__":
    unittest.main()


