# Forecast error report

## Where a model loses to seasonal-naive

- holt_winters: overall = all
- holt_winters: zone_group = busy city
- holt_winters: hour_band = 00-05
- holt_winters: hour_band = 06-09
- holt_winters: hour_band = 10-15

## All results

```
       model    segment      value    mae  baseline_mae  wape  baseline_wape  loses_to_baseline
    lightgbm    overall        all  3.606         3.945 0.218          0.238              False
    lightgbm zone_group    airport 19.243        22.595 0.179          0.210              False
    lightgbm zone_group  busy city 22.792        23.683 0.167          0.174              False
    lightgbm zone_group other city  2.728         3.011 0.245          0.270              False
    lightgbm  hour_band      00-05  1.943         2.150 0.287          0.318              False
    lightgbm  hour_band      06-09  2.583         2.822 0.213          0.233              False
    lightgbm  hour_band      10-15  3.411         3.548 0.171          0.178              False
    lightgbm  hour_band      16-19  5.756         6.410 0.225          0.250              False
    lightgbm  hour_band      20-23  5.267         5.893 0.244          0.273              False
holt_winters    overall        all 27.270        24.993 0.191          0.175               True
holt_winters zone_group    airport 34.523        36.780 0.169          0.180              False
holt_winters zone_group  busy city 26.464        23.683 0.194          0.174               True
holt_winters  hour_band      00-05 17.716        11.103 0.534          0.335               True
holt_winters  hour_band      06-09 24.517        14.818 0.254          0.154               True
holt_winters  hour_band      10-15 26.175        22.611 0.137          0.118               True
holt_winters  hour_band      16-19 37.889        44.523 0.155          0.183              False
holt_winters  hour_band      20-23 35.378        40.045 0.194          0.219              False
```
