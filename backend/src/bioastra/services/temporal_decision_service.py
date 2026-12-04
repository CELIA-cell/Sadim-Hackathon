from pathlib import Path
import json
import pandas as pd

from engine import temporal


class TemporalDecisionService:
    def __init__(self, model_path=None):
        self.model_path = Path(
            model_path or temporal.MODEL
        )
        self._model = None

    def load_model(self):
        if self._model is None:
            if not self.model_path.exists():
                raise FileNotFoundError(
                    f"Temporal model not found: {self.model_path}"
                )

            with self.model_path.open("r", encoding="utf-8") as f:
                self._model = json.load(f)

            if self._model.get("decision_version") != 2:
                raise ValueError(
                    "Incompatible temporal model version"
                )

        return self._model

    def assess(self, history, inventory=None):
        """
        Execute the actual temporal decision engine.

        history:
            DataFrame containing historical crew biometrics
            and environmental observations.

        inventory:
            Current onboard inventory snapshot.
        """

        if not isinstance(history, pd.DataFrame):
            history = pd.DataFrame(history)

        if history.empty:
            raise ValueError("Crew history cannot be empty")

        model = self.load_model()

        # Execute the real engine.
        result = temporal.assess(
            history=history,
            inventory=inventory or {},
            model=model,
        )

        if result.empty:
            raise ValueError("Temporal engine returned no results")

        return result

    def assess_latest(self, history, inventory=None):
        """
        Return the latest decision for each crew member.
        """

        result = self.assess(history, inventory)

        result = result.sort_values("timestamp")

        latest = (
            result.groupby("crew_id", sort=False)
            .tail(1)
            .reset_index(drop=True)
        )

        return latest