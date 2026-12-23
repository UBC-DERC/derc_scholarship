from pathlib import Path

import pytest
from pydantic import ValidationError

from derc_scholarship.initialize import InitConfig, Transform
from derc_scholarship.scale import scale

FIXTURE = Path(__file__).parent / "fixtures" / "init_sample.yml"


def test_initconfig_loads():
    cfg = InitConfig.load(FIXTURE)
    assert len(cfg.researchers) == 4
    assert cfg.researchers[0].id == "A5013261223"
    assert cfg.researchers[0].start_year == 2002
    assert cfg.researchers[0].end_year is None
    assert cfg.openalex.endswith("api.openalex.org")
    assert cfg.keywords.transform is Transform.none
    assert cfg.keywords.cutoff == 2


def test_author_stubs_id_only():
    stubs = InitConfig.load(FIXTURE).author_stubs()
    assert stubs[0].openalexid == "A5013261223"
    assert all(s.display_name is None and s.orcid is None for s in stubs)


def test_rejects_unknown_key():
    with pytest.raises(ValidationError):
        InitConfig.model_validate({"researchers": [{"id": "A1"}], "OPENALEX": "x", "bogus": 1})


def test_scale():
    assert scale(4, Transform.sqrt) == 2.0
    assert scale(9, Transform.log10) == 1.0
    assert scale(5, Transform.none) == 5.0
