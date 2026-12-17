# Model validation log

Sessions and observations from the owner, compared with
`fct_surf_conditions`. Only observed sessions become surfability assertions
in `dbt_project/models/marts/unit_tests.yml`; expectations for spots the
owner did not visit are tested for wind classification only.

| Date (local) | Spot | Observed | Model before | Change | Model after |
|---|---|---|---|---|---|
| Sat 2026-12-12, afternoon | Scheveningen Noord | Good: SW wind, good waves | Surfable, but 11-14h labelled `cross` | Offshore sector widened to the full SW compass bucket (to 247.5) | `offshore`, surfable 12-16h |
| Sat 2026-12-12, afternoon | Katwijk | **Not observed** (owner was at Scheveningen); expected side-onshore | `cross`, surfable | New `side_onshore` class (wind 45-90 degrees off the shore normal, outside the offshore sector) | `side_onshore`, not surfable under `starter_v1` |

Interpolated wind that afternoon was 205-235 degrees at 7-8 m/s, with
Hm0 ~1.5 m and T1/3 ~7 s at platform Alpha.

## 2026-12-17: owner feedback on wind

* Onshore is surfable, just less nice; light side-shore is still nice.
* Scoring replaced by the forecast app's model (ADR 0006). On 12 Dec,
  Scheveningen Noord scores 4-5 (offshore) and Katwijk 3-4 (side_hard with
  big waves), both surfable; Katwijk remains unobserved.
* Reference cases from the app's tests are locked in as a dbt unit test.
