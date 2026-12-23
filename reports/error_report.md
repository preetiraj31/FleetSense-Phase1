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
    lightgbm    overall        all  3.616         3.962 0.217          0.238              False
    lightgbm zone_group    airport 19.607        22.815 0.181          0.210              False
    lightgbm zone_group  busy city 22.822        24.049 0.165          0.174              False
    lightgbm zone_group other city  2.733         3.012 0.245          0.270              False
    lightgbm  hour_band      00-05  1.961         2.165 0.288          0.318              False
    lightgbm  hour_band      06-09  2.607         2.828 0.214          0.232              False
    lightgbm  hour_band      10-15  3.420         3.570 0.171          0.179              False
    lightgbm  hour_band      16-19  5.756         6.428 0.224          0.250              False
    lightgbm  hour_band      20-23  5.262         5.911 0.242          0.272              False
holt_winters    overall        all 27.980        25.371 0.193          0.175               True
holt_winters zone_group    airport 35.088        37.272 0.170          0.180              False
holt_winters zone_group  busy city 27.190        24.049 0.197          0.174               True
holt_winters  hour_band      00-05 19.652        12.305 0.439          0.275               True
holt_winters  hour_band      06-09 24.974        15.304 0.253          0.155               True
holt_winters  hour_band      10-15 26.536        22.648 0.142          0.121               True
holt_winters  hour_band      16-19 37.617        43.815 0.159          0.185              False
holt_winters  hour_band      20-23 36.006        40.676 0.193          0.219              False
```
