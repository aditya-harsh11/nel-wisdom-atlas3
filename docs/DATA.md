# Data

Every number on the site comes from the public sources below. `pipeline/build_data.py` merges them on the 5-digit county FIPS code into `site/counties.csv` and `site/states.csv`, and writes labels, units and source notes for each measure into `site/catalog.json`. The site shows whatever `catalog.json` lists.

## Sources

| Source | Published by | Period | Used for |
| --- | --- | --- | --- |
| [Wisconsin Diversity Opinion Maps (WISDOM)](https://ids.wisc.edu/wisdom/) | Institute for Diversity Science, UW–Madison | Ipsos KnowledgePanel survey, July 2026 (n = 4,775), MRP estimates | 25 measures. Modeled share of adults who agree. Read from the public map layer; the official data download has not been released yet. |
| [American Community Survey 5-year estimates](https://www.census.gov/programs-surveys/acs) | U.S. Census Bureau | 2020–2024 | 12 measures. Tables B01003, B03002, B05002, B15003, B17001, B19001, B19001B, B19001H, B19013, B19083. |
| [2024 presidential returns by county](https://github.com/tonmcg/US_County_Level_Election_Results_08-24) | Compiled by T. McGovern from state reporting | 2024 | 1 measures. Alaska reports by election district, so Alaska boroughs have no value. |
| [County Health Rankings analytic data](https://www.countyhealthrankings.org/) | University of Wisconsin Population Health Institute | 2025 release | 14 measures. Race-specific values are suppressed where counts are small. |
| [Social Capital Atlas](https://www.socialcapital.org/) | Chetty et al. (2022), Opportunity Insights and Meta | 2022 release | 7 measures. Uses 2018 county boundaries, so Connecticut planning regions have no value. |
| [Opportunity Atlas county outcomes](https://www.opportunityatlas.org/) | Opportunity Insights | 1978–83 birth cohorts | 2 measures. Uses 2010 county boundaries. |
| [Fatal Force database](https://github.com/washingtonpost/data-police-shootings) | The Washington Post | 2015–2024 | 2 measures. Fatal police shootings, placed in counties by their coordinates. |

## How the WISDOM estimates were obtained

The institute's map is an ArcGIS Experience page that reads a public feature layer. `pipeline/fetch_data.sh` queries that layer directly:

```
https://services9.arcgis.com/BFYSApPn519hzSD5/arcgis/rest/services/USA_Combined_Local_Joined_Q1/FeatureServer/0/query
```

It returns 3,201 rows: 3,144 counties, the 50 states and DC (a few appear twice; the pipeline keeps the first), and one national row. Values are shares from 0 to 1; the pipeline multiplies them by 100. This layer is not a documented data release, so its address or contents can change without notice. `data/snapshots/wisdom_rows_2026-11-24.json` is the copy every current number was built from.

The institute describes its method on its WISDOM page under Methodology: an Ipsos KnowledgePanel survey of 4,775 adults in July 2026, multilevel regression and post-stratification, and no published margins of error.

## Survey items (25)

The site shows the share of adults estimated to agree, answer yes, or (for the slider item) lean toward societal causes. U.S. figures are the institute's own national estimates.

| Key | Item | Group | U.S. |
| --- | --- | --- | --- |
| `discrim_minority` | Is discrimination against racial/ethnic minority groups a serious problem in the US today? | Is discrimination a serious problem? | 67.0% |
| `discrim_women` | Is discrimination against women a serious problem in the US today? | Is discrimination a serious problem? | 53.5% |
| `discrim_religious` | Is discrimination against religious minorities (for example Jews, Muslims) a serious problem in the US today? | Is discrimination a serious problem? | 65.9% |
| `discrim_disability` | Is discrimination against people with disabilities a serious problem in the US today? | Is discrimination a serious problem? | 54.3% |
| `discrim_lgbtq` | Is discrimination against LGBTQ people a serious problem in the US today? | Is discrimination a serious problem? | 58.3% |
| `discrim_immigrant` | Is discrimination against immigrants a serious problem in the US today? | Is discrimination a serious problem? | 69.6% |
| `diversity_success` | Diversity of employee backgrounds – including race, gender, age, and life experiences – helps companies be more successful. | Beliefs about diversity and disparities | 69.1% |
| `white_discrim_equal` | White people face as much discrimination as people of color in the U.S. today. | Beliefs about diversity and disparities | 42.2% |
| `racial_disparities_societal` | What are racial disparities in education and wealth due to? (slider from individual factors to societal factors) | Beliefs about diversity and disparities | 59.8% |
| `favor_di_programs` | I am in favor of diversity and inclusion programs that have been shown to be effective in rigorous evaluation studies. | Support for policies | 71.3% |
| `fund_disparity_research` | We should fund more research on the best methods to reduce disparities between groups defined by race, gender, and other demographic characteristics. | Support for policies | 63.2% |
| `training_blame_white` | Many diversity training workshops blame White people or try to make them feel guilty. | Support for policies | 53.4% |
| `favor_protection_policies` | I am in favor of policies that protect members of minority groups from discrimination. | Support for policies | 83.4% |
| `affordable_housing_integration` | It is important to develop affordable housing options in middle-class neighborhoods to promote racial integration. | Support for policies | 68.5% |
| `schools_not_teach_racism` | Public schools should not be required to teach the history of racism and discrimination in the U.S. | Support for policies | 22.0% |
| `reduce_policing_disparities` | I support policies aimed at reducing racial disparities in policing. | Support for policies | 80.2% |
| `reduce_health_disparities` | I support policies aimed at reducing racial disparities in health outcomes. | Support for policies | 83.0% |
| `equal_access_employment` | I support policies that promote equality of access to employment regardless of race, gender, religion, disabilities, and sexual orientation. | Support for policies | 89.6% |
| `welcoming_environment` | I frequently try to create a welcoming environment for individuals from other racial groups in my community. | Self-reported behavior | 87.4% |
| `confront_discrimination` | I would confront a friend if they discriminated against someone else. | Self-reported behavior | 87.2% |
| `hesitant_biased_company` | I would be hesitant to apply for a job at a company that is known to be biased against a particular social group defined by race, gender, or another demographic characteristic. | Self-reported behavior | 78.0% |
| `uncomfortable_interaction` | I feel uncomfortable interacting with people whose race or cultural background is different from my own. | Self-reported behavior | 15.1% |
| `officials_equal_opportunity` | Elected officials should put forth legislation that ensures equal access to personal and professional opportunity. | Who should act? | 80.2% |
| `leaders_accountable_inclusion` | Leaders in organizations should be held accountable for fostering an inclusive workplace culture and achieving measurable diversity goals. | Who should act? | 74.7% |
| `bothered_white_minority` | I am bothered by the projection that White people will eventually be a numerical minority in the U.S. | Demographic change | 38.1% |

## Outside measures (38)

"Counties" is how many of the 3,144 counties have a value.

| Key | Measure | Group | Unit | Source | Counties | Definition |
| --- | --- | --- | --- | --- | --- | --- |
| `trump24` | Trump vote share, 2024 | Politics and demographics | % | Election returns | 3,116 | Share of all presidential votes cast for Donald Trump in 2024. |
| `ba_plus` | Adults with a bachelor's degree | Politics and demographics | % | ACS | 3,144 | Share of adults 25 and older with a bachelor's degree or higher. |
| `med_income` | Median household income | Politics and demographics | $ | ACS | 3,143 | Median household income in the past 12 months. |
| `poverty` | Poverty rate | Politics and demographics | % | ACS | 3,144 | Share of people below the federal poverty line. |
| `density` | Population density | Politics and demographics | per sq mi | ACS | 3,144 | Residents per square mile of land. Analysed on a log scale. |
| `pct_nhwhite` | Non-Hispanic White residents | Politics and demographics | % | ACS | 3,144 | Share of residents who are non-Hispanic White. |
| `pct_black` | Black residents | Politics and demographics | % | ACS | 3,144 | Share of residents who are non-Hispanic Black. |
| `pct_hispanic` | Hispanic residents | Politics and demographics | % | ACS | 3,144 | Share of residents who are Hispanic or Latino. |
| `pct_foreign` | Foreign-born residents | Politics and demographics | % | ACS | 3,144 | Share of residents born outside the United States. |
| `diversity_index` | Racial and ethnic diversity index | Politics and demographics | /100 | ACS | 3,144 | Chance that two residents picked at random belong to different racial or ethnic groups. |
| `ice_race_income` | Racialized economic segregation (ICE) | Segregation and inequality | – | ACS | 3,144 | Index of Concentration at the Extremes: high-income White households minus low-income Black households, over all households. From −1 (deprived) to +1 (privileged). The exposure in Zhang et al. (2023). |
| `ice_income` | Income concentration (ICE) | Segregation and inequality | – | ACS | 3,144 | Households earning $100,000 or more minus households under $25,000, over all households. |
| `seg_bw` | Black/White residential segregation | Segregation and inequality | /100 | County Health Rankings | 2,064 | Dissimilarity index: share of either group that would have to move for an even spread. |
| `school_seg` | School segregation | Segregation and inequality | – | County Health Rankings | 2,931 | How unevenly students of different races are spread across schools. 0 is even, 1 is fully segregated. |
| `gini` | Income inequality (Gini) | Segregation and inequality | – | ACS | 3,144 | Gini index of household income. 0 is perfect equality. |
| `inc_ratio_bw` | Black-to-White household income ratio | Segregation and inequality | × | County Health Rankings | 1,767 | Median Black household income divided by median White household income. |
| `pay_gap` | Women's pay per dollar of men's | Segregation and inequality | $ | County Health Rankings | 3,135 | Women's median earnings for each dollar of men's median earnings. |
| `life_exp` | Life expectancy | Health | yrs | County Health Rankings | 3,060 | Average years a person can expect to live. |
| `prem_mort` | Premature death rate | Health | per 100k | County Health Rankings | 3,080 | Age-adjusted deaths before age 75 per 100,000 residents. |
| `le_gap_bw` | White–Black life expectancy gap | Health | yrs | County Health Rankings | 1,267 | White life expectancy minus Black life expectancy. The outcome family in Leitner et al. (2016). |
| `prem_ratio_bw` | Black-to-White premature death ratio | Health | × | County Health Rankings | 1,433 | Black premature death rate divided by the White rate. |
| `infant_mort` | Infant mortality | Health | per 1k | County Health Rankings | 1,172 | Infant deaths per 1,000 live births. |
| `uninsured` | Uninsured under 65 | Health | % | County Health Rankings | 3,143 | Share of residents under 65 without health insurance. |
| `mental_days` | Poor mental health days | Health | days | County Health Rankings | 3,144 | Average mentally unhealthy days reported in the past 30. |
| `child_pov` | Children in poverty | Health | % | County Health Rankings | 3,143 | Share of people under 18 in poverty. |
| `homicide` | Homicide rate | Health | per 100k | County Health Rankings | 1,425 | Deaths by homicide per 100,000 residents. |
| `ec` | Economic connectedness | Social capital | – | Social Capital Atlas | 3,009 | How many high-income friends low-income residents have, relative to an even mix. The headline measure in Chetty et al. (2022). |
| `exposure` | Exposure to high-income people | Social capital | – | Social Capital Atlas | 3,003 | Share of high-income people in low-income residents' groups, relative to an even mix. |
| `friend_bias` | Friending bias | Social capital | – | Social Capital Atlas | 3,003 | How much less low-income residents befriend the high-income people they are exposed to. |
| `clustering` | Friendship clustering | Social capital | – | Social Capital Atlas | 3,080 | How often two friends of a person are friends with each other. |
| `support_ratio` | Support ratio | Social capital | – | Social Capital Atlas | 3,080 | Share of friendships where the pair has at least one friend in common. |
| `volunteering` | Volunteering rate | Social capital | % | Social Capital Atlas | 3,080 | Share of Facebook users in volunteering or activism groups. |
| `civic_orgs` | Civic organizations | Social capital | per 1k | Social Capital Atlas | 3,080 | Facebook pages of civic organizations per 1,000 users. |
| `turnout` | Voter turnout | Social capital | % | County Health Rankings | 3,104 | Share of citizens 18 and older who voted in the 2020 presidential election. |
| `mobility` | Upward mobility | Economic mobility | pctile | Opportunity Atlas | 3,128 | Average adult income percentile of children raised by parents at the 25th percentile. |
| `mobility_gap_bw` | White–Black mobility gap | Economic mobility | pctile | Opportunity Atlas | 1,907 | White minus Black adult income percentile for children raised at the 25th percentile. |
| `police_rate` | Fatal police shootings | Policing | per 1M/yr | Fatal Force | 3,144 | People shot and killed by police per million residents per year, 2015–2024. |
| `police_black_disp` | Black over-representation in police shootings | Policing | pts | Fatal Force | 177 | Black share of people shot and killed by police minus the Black share of residents. Shown where at least 10 deaths have a known race. The outcome family in Hehman et al. (2018). |

## Known gaps and quirks

- **Alaska has no vote share.** Alaska reports presidential results by election district, not borough.
- **Connecticut is missing from the Social Capital Atlas and Opportunity Atlas measures.** Both use older county boundaries; the WISDOM estimates and the Census files use Connecticut's newer planning regions.
- **Race-specific health measures are suppressed in small counties** by County Health Rankings, so the White–Black and Black-to-White measures cover 1,267 to 1,767 counties.
- **Police measures.** Of 10,430 fatal police shootings in the Washington Post database for 2015–2024, 9,609 were placed in a county, by coordinates where given and otherwise by county name. Black over-representation is shown only where at least 10 deaths have a known race: 177 counties.
- **State values.** WISDOM and County Health Rankings publish state figures, and those are used. Census measures and vote share are recomputed from county counts. For the Social Capital Atlas, the Opportunity Atlas and the police measures, a state's value is the population-weighted average of its counties (police measures are recomputed from counts).
- **Population density** is analysed on a log scale.

## How the outside measures were computed

The exact formulas are in `pipeline/build_data.py`. The less obvious ones:

- **Diversity index:** 1 minus the sum of squared shares of eight racial and ethnic groups (ACS table B03002), times 100.
- **Index of Concentration at the Extremes, race and income:** (White households earning $100,000 or more, minus Black households earning under $25,000) divided by all households (ACS B19001, B19001H, B19001B).
- **Index of Concentration at the Extremes, income:** (households at $100,000 or more, minus households under $25,000) divided by all households.
- **Median household income and Gini** for states are population-weighted averages of county values.

## Rebuilding

See the README. With the raw files from 2026-11-24, the pipeline reproduces the live `counties.csv` and `states.csv` exactly. Recorded versions: numpy 2.5, pandas 3.0, pyshp 3.1, shapely 2.2, mapshaper 0.8.10.
