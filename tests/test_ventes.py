import pandas as pd
import pytest

from ventes.donnees import creer_base, lire_totaux, simuler
from ventes.modele import HORIZON, erreurs, previsions, variables


@pytest.fixture(scope="module")
def totaux(tmp_path_factory):
    base = tmp_path_factory.mktemp("base") / "test.db"
    creer_base(base)
    return lire_totaux(base)


def test_total_sql_egale_la_somme(totaux):
    _, ventes = simuler()
    assert totaux["total"].sum() == pytest.approx(ventes["montant"].sum())
    assert totaux.index.is_unique


def test_aucune_fuite_du_futur(totaux):
    """Changer les ventes des 7 derniers jours ne doit pas changer les variables du dernier jour."""
    modifie = totaux.copy()
    modifie.iloc[-HORIZON:, modifie.columns.get_loc("total")] = 999_999
    pd.testing.assert_series_equal(variables(totaux).iloc[-1], variables(modifie).iloc[-1])


def test_entrainement_ignore_la_periode_de_test(totaux):
    x = variables(totaux).dropna()
    y = totaux.loc[x.index, "total"]
    debut = pd.Timestamp("2026-06-24")
    modifie = y.copy()
    modifie[modifie.index > debut - pd.Timedelta(days=HORIZON)] = 0
    a, b = previsions(x, y, debut, x.index[-1]), previsions(x, modifie, debut, x.index[-1])
    pd.testing.assert_frame_equal(a.drop(columns="Vrai"), b.drop(columns="Vrai"))


def test_jour_manquant_refuse(totaux):
    with pytest.raises(ValueError):
        variables(totaux.drop(totaux.index[50]))


def test_erreurs():
    e = erreurs(pd.Series([100.0, 200.0]), [110.0, 180.0])
    assert e == {"erreur_moyenne": 15.0, "erreur_pourcent": pytest.approx(10.0)}
