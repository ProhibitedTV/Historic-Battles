# Teutoburg population and art budget
Velleius Paterculus 2.117 records three legions, six cohorts and three cavalry formations. The nominal 4,800/480/480 values are production assumptions, not a known muster roll. Default Roman cast 18,720 includes officers; default coalition 20,000 is an editorial scenario only. Alternative 10,000 and 30,000 are sensitivity cases, not sourced bounds. No exact coalition headcount, casualty count, historic appearance or placement is asserted.
64 reusable body meshes, 128 interchangeable head assets, 84 wardrobe sets, 12 high-detail hero upgrades (subset of bodies), 12 horse base models. 1,440 nominal riding horses, separate from personnel. Accessories, civilians, baggage, pack animals and equipment-specific research are outstanding. These budgets are art targets, not existing assets or necessarily all compatible combinations. Require validated compatibility per role, rig weights, material review, period evidence and approved LODs. Use high detail in foreground, reduced skinned meshes in midground, animated instancing for distant extras. Never represent all roster entries in every shot; no inferred historical positions or choreography. No combat simulation implemented.
```powershell
python tools/cast_plan.py 009-teutoburg-forest --out D:\Historic-Battles\cast
```
Outputs deterministic identity roster and SHA-bound summary; no GPU, models or Anubis execution needed. 

## Full-film population goal
Plan for approximately **40,000 distinct human identities** across the film, using the existing nominal roster of 38,720 as its initial planning baseline. The remaining 1,280 identity capacity is a production reserve, not a historical estimate of civilians or another population. Civilian and logistical representation needs separate evidence and approved art. Count distinct validated identities, not repeated appearances, asset components or horses. This is an overall art and film-population target, not a claim that every person is visible in a single shot. No placement, movements or combat behavior are specified by this goal. The actual approved population remains unverified; the landscape pilot is unchanged.

## Named historical identities
Use the [Roman legion roster](roman-legion-roster.md) and [machine-readable evidence inventory](roman-legion-roster.json) before authoring any named Roman character or unit-specific insignia. Keep unknown affiliations null. Anonymous production IDs are illustrative and do not become historical names.
