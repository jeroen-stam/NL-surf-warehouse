# Model validation log

Sessions and observations from the owner, compared with
`fct_surf_conditions`. Confirmed cases become dbt unit tests in
`dbt_project/models/marts/unit_tests.yml`.

| Date (local) | Spot | Observed | Model before | Change | Model after |
|---|---|---|---|---|---|
| Sat 2026-12-12, afternoon | Scheveningen Noord | Good: SW wind, good waves | Surfable, but 11-14h labelled `cross` | Offshore sector widened to the full SW compass bucket (to 247.5) | `offshore`, surfable 12-16h |
| Sat 2026-12-12, afternoon | Katwijk | Side-onshore | `cross`, surfable | New `side_onshore` class (wind within 90 degrees of the shore normal, outside the offshore sector) | `side_onshore`, not surfable |

Interpolated wind that afternoon was 205-235 degrees at 7-8 m/s, with
Hm0 ~1.5 m and T1/3 ~7 s at platform Alpha.
