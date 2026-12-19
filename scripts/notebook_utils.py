import time

import numpy as np
import pandas as pd
from IPython.display import Markdown, display
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV


def clean(data, features, type_col):
    cleaned = data.copy()
    cleaned[features] = cleaned[features].replace([np.inf, -np.inf], np.nan)
    n_incomplete = int(cleaned[features].isna().any(axis=1).sum())
    cleaned = cleaned.dropna(subset=features)
    before = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=features + [type_col])
    report = {
        "n_initial": len(data),
        "n_incomplete_removed": n_incomplete,
        "n_duplicates_removed": before - len(cleaned),
        "n_final": len(cleaned),
    }
    return cleaned.reset_index(drop=True), report


def make_strata(data, type_col, target_col, min_count=10):
    counts = data[type_col].value_counts()
    rare = list(counts[counts < min_count].index)
    strata = data[type_col].where(
        ~data[type_col].isin(rare),
        "rare_" + data[target_col].astype(str),
    )
    singletons = strata.value_counts().loc[lambda values: values < 2].index
    if len(singletons):
        strata = strata.where(
            ~strata.isin(singletons),
            strata.value_counts().idxmax(),
        )
    return strata, rare


def undersample(data, type_col, target_col, seed=42):
    counts = data[target_col].value_counts()
    minority, n_min = counts.idxmin(), int(counts.min())
    majority = data[data[target_col] != minority]
    fraction = n_min / len(majority)
    picked = pd.concat(
        [
            group.sample(
                min(len(group), max(1, int(round(len(group) * fraction)))),
                random_state=seed,
            )
            for _, group in majority.groupby(type_col)
        ]
    )
    if len(picked) > n_min:
        picked = picked.sample(n_min, random_state=seed)
    elif len(picked) < n_min:
        remaining = majority.drop(picked.index)
        picked = pd.concat(
            [picked, remaining.sample(n_min - len(picked), random_state=seed)]
        )
    balanced = pd.concat(
        [data[data[target_col] == minority], picked]
    ).sample(frac=1, random_state=seed).reset_index(drop=True)
    return balanced, int(1 - minority)


def fit_one(name, estimator, grid, X_train, y_train, cv):
    started = time.time()
    search = GridSearchCV(
        estimator,
        grid,
        scoring="balanced_accuracy",
        cv=cv,
        n_jobs=-1,
        refit=True,
        return_train_score=True,
    ).fit(X_train, y_train)
    seconds = time.time() - started
    best_index = search.best_index_
    best_params = {
        key.replace("clf__", ""): value
        for key, value in search.best_params_.items()
    }
    validation_score = search.best_score_
    validation_std = search.cv_results_["std_test_score"][best_index]
    train_score = search.cv_results_["mean_train_score"][best_index]
    row = {
        "Modèle": name,
        "Meilleurs paramètres": best_params,
        "Exactitude équilibrée (CV)": validation_score,
        "± écart-type": validation_std,
        "Temps (s)": seconds,
    }

    results = pd.DataFrame(search.cv_results_)
    top = pd.DataFrame(
        {
            "paramètres": results["params"]
            .apply(
                lambda params: {
                    key.replace("clf__", ""): value
                    for key, value in params.items()
                }
            )
            .astype(str),
            "apprentissage (plis)": results["mean_train_score"],
            "validation (plis)": results["mean_test_score"],
            "écart-type": results["std_test_score"],
        }
    ).sort_values("validation (plis)", ascending=False).head(6)
    display(
        top.style.format(
            {
                "apprentissage (plis)": "{:.4f}",
                "validation (plis)": "{:.4f}",
                "écart-type": "{:.4f}",
            }
        )
    )

    gap = (train_score - validation_score) * 100
    level = (
        "faible (le modèle généralise bien)"
        if gap < 2
        else "modéré"
        if gap < 8
        else "important (signe de surapprentissage)"
    )
    display(
        Markdown(
            f"""**Résultat — {name}.** Meilleurs paramètres : `{best_params}`. Exactitude équilibrée en validation croisée : **{validation_score:.2%}** (± {validation_std:.2%} entre plis),
contre {train_score:.2%} sur les données d'apprentissage des plis. L'écart apprentissage − validation est de {gap:.1f} point(s) : {level}. Temps de réglage : {seconds:.1f} s."""
        )
    )
    return search, row


def score(y_true, predictions, probabilities):
    return {
        "Accuracy": accuracy_score(y_true, predictions),
        "Exactitude équilibrée": balanced_accuracy_score(y_true, predictions),
        "Précision (attaque)": precision_score(
            y_true, predictions, pos_label=1, zero_division=0
        ),
        "Rappel (attaque)": recall_score(
            y_true, predictions, pos_label=1, zero_division=0
        ),
        "F1 (attaque)": f1_score(y_true, predictions, pos_label=1, zero_division=0),
        "Précision (normal)": precision_score(
            y_true, predictions, pos_label=0, zero_division=0
        ),
        "Rappel (normal)": recall_score(
            y_true, predictions, pos_label=0, zero_division=0
        ),
        "F1 (normal)": f1_score(y_true, predictions, pos_label=0, zero_division=0),
        "F1 macro": f1_score(y_true, predictions, average="macro"),
        "ROC-AUC": (
            roc_auc_score(y_true, probabilities)
            if len(np.unique(probabilities)) > 1
            else 0.5
        ),
    }
