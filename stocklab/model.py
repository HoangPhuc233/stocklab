"""Step 3: train on the past, predict the next year, move one year forward and repeat."""
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import FEATURES, TEST_START

MODELS = {
    "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression()),
    "boosting": lambda: HistGradientBoostingClassifier(
        max_iter=150, learning_rate=0.05, max_leaf_nodes=8, min_samples_leaf=200, random_state=0),
}


def training_rows(data: pd.DataFrame, year: int) -> pd.DataFrame:
    """Rows whose answer was already known before the test year starts.

    Checking only the date of the row is not enough: a row from mid-December has an answer
    that is known in January, so it would leak the test year into the training data.
    """
    return data[data.known_on < pd.Timestamp(year, 1, 1)]


def walk_forward(features: pd.DataFrame, labels: pd.DataFrame, start: int = TEST_START) -> pd.DataFrame:
    """Return a score for every stock and day of the test years, one column per model."""
    data = features.merge(labels, on=["ticker", "date"], how="left")
    parts = []
    for year in range(start, data.date.dt.year.max() + 1):
        train, test = training_rows(data, year), data[data.date.dt.year == year]
        out = test[["ticker", "date", "beats_median", "future_ret"]].copy()
        for name, make in MODELS.items():
            model = make().fit(train[FEATURES], train.beats_median)
            out[name] = model.predict_proba(test[FEATURES])[:, 1]
        parts.append(out)
    return pd.concat(parts, ignore_index=True)


def score_by_year(pred: pd.DataFrame) -> pd.DataFrame:
    """AUC per year: 0.5 means a coin flip, 1.0 means always right."""
    known = pred.dropna(subset=["beats_median"])
    rows = [{"year": str(y), "rows": len(g), **{m: roc_auc_score(g.beats_median, g[m]) for m in MODELS}}
            for y, g in known.groupby(known.date.dt.year)]
    rows.append({"year": "all", "rows": len(known), **{m: roc_auc_score(known.beats_median, known[m]) for m in MODELS}})
    return pd.DataFrame(rows).round(3)


def wrong_way(features: pd.DataFrame, labels: pd.DataFrame, start: int = TEST_START) -> pd.DataFrame:
    """The common mistake, kept here on purpose: mix all the days and split them at random.

    Days next to each other share almost the same answer, so the model has already seen the exam.
    """
    data = features.merge(labels, on=["ticker", "date"]).sort_values(["date", "ticker"], ignore_index=True)
    flexible = HistGradientBoostingClassifier(max_iter=400, max_leaf_nodes=63, random_state=0)
    data["score"] = cross_val_predict(flexible, data[FEATURES], data.beats_median,
                                      cv=KFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    return data[data.date.dt.year >= start]
