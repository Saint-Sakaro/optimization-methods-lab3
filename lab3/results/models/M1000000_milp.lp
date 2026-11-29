\ File written by HiGHS .lp file handler
min
 obj: -2 z_P01 -6 z_P02 -5 z_P03 -8 z_P04 -9 z_P05 -6 z_P06 -10 z_P07 -5 z_P08 -7 z_P09 -10 z_P10 -4 z_P11 -9 z_P12 -5 z_P13 -2 z_P14 -7 z_P15 -7 z_P16 -4 z_P17 -2 z_P18 -9 z_P19 -6 z_P20 
st
 budget: +15 C01 +14 C02 +14 C03 +15 C04 +11 C05 +9 C06 +9 C07 +13 C08 +14 C09 +16 C10 +12 C11 +13 C12 +10 C13 +14 C14 +14 C15 <= +42
 coverage_P01: +1 C01 +1 C02 -1000000 z_P01 >= -999999
 reverse_P01: +1 C01 +1 C02 -2 z_P01 <= +0
 coverage_P02: +1 C01 +1 C02 +1 C03 -1000000 z_P02 >= -999999
 reverse_P02: +1 C01 +1 C02 +1 C03 -3 z_P02 <= +0
 coverage_P03: +1 C02 +1 C03 +1 C04 -1000000 z_P03 >= -999999
 reverse_P03: +1 C02 +1 C03 +1 C04 -3 z_P03 <= +0
 coverage_P04: +1 C03 +1 C04 +1 C05 -1000000 z_P04 >= -999999
 reverse_P04: +1 C03 +1 C04 +1 C05 -3 z_P04 <= +0
 coverage_P05: +1 C04 +1 C05 -1000000 z_P05 >= -999999
 reverse_P05: +1 C04 +1 C05 -2 z_P05 <= +0
 coverage_P06: +1 C01 +1 C02 +1 C06 +1 C07 -1000000 z_P06 >= -999999
 reverse_P06: +1 C01 +1 C02 +1 C06 +1 C07 -4 z_P06 <= +0
 coverage_P07: +1 C02 +1 C03 +1 C06 +1 C07 +1 C08 -1000000 z_P07 >= -999999
 reverse_P07: +1 C02 +1 C03 +1 C06 +1 C07 +1 C08 -5 z_P07 <= +0
 coverage_P08: +1 C02 +1 C03 +1 C04 +1 C07 +1 C08 +1 C09 -1000000 z_P08 >= -999999
 reverse_P08: +1 C02 +1 C03 +1 C04 +1 C07 +1 C08 +1 C09 -6 z_P08 <= +0
 coverage_P09: +1 C03 +1 C04 +1 C05 +1 C08 +1 C09 +1 C10 -1000000 z_P09 >= -999999
 reverse_P09: +1 C03 +1 C04 +1 C05 +1 C08 +1 C09 +1 C10 -6 z_P09 <= +0
 coverage_P10: +1 C05 +1 C09 +1 C10 -1000000 z_P10 >= -999999
 reverse_P10: +1 C05 +1 C09 +1 C10 -3 z_P10 <= +0
 coverage_P11: +1 C06 +1 C07 +1 C11 -1000000 z_P11 >= -999999
 reverse_P11: +1 C06 +1 C07 +1 C11 -3 z_P11 <= +0
 coverage_P12: +1 C06 +1 C07 +1 C08 +1 C11 +1 C12 +1 C13 -1000000 z_P12 >= -999999
 reverse_P12: +1 C06 +1 C07 +1 C08 +1 C11 +1 C12 +1 C13 -6 z_P12 <= +0
 coverage_P13: +1 C07 +1 C08 +1 C09 +1 C13 +1 C14 -1000000 z_P13 >= -999999
 reverse_P13: +1 C07 +1 C08 +1 C09 +1 C13 +1 C14 -5 z_P13 <= +0
 coverage_P14: +1 C08 +1 C09 +1 C10 +1 C14 +1 C15 -1000000 z_P14 >= -999999
 reverse_P14: +1 C08 +1 C09 +1 C10 +1 C14 +1 C15 -5 z_P14 <= +0
 coverage_P15: +1 C09 +1 C10 +1 C14 +1 C15 -1000000 z_P15 >= -999999
 reverse_P15: +1 C09 +1 C10 +1 C14 +1 C15 -4 z_P15 <= +0
 coverage_P16: +1 C11 +1 C12 -1000000 z_P16 >= -999999
 reverse_P16: +1 C11 +1 C12 -2 z_P16 <= +0
 coverage_P17: +1 C11 +1 C12 +1 C13 -1000000 z_P17 >= -999999
 reverse_P17: +1 C11 +1 C12 +1 C13 -3 z_P17 <= +0
 coverage_P18: +1 C12 +1 C13 +1 C14 -1000000 z_P18 >= -999999
 reverse_P18: +1 C12 +1 C13 +1 C14 -3 z_P18 <= +0
 coverage_P19: +1 C13 +1 C14 +1 C15 -1000000 z_P19 >= -999999
 reverse_P19: +1 C13 +1 C14 +1 C15 -3 z_P19 <= +0
 coverage_P20: +1 C14 +1 C15 -1000000 z_P20 >= -999999
 reverse_P20: +1 C14 +1 C15 -2 z_P20 <= +0
bounds
 C01 <= 1
 C02 <= 1
 C03 <= 1
 C04 <= 1
 C05 <= 1
 C06 <= 1
 C07 <= 1
 C08 <= 1
 C09 <= 1
 C10 <= 1
 C11 <= 1
 C12 <= 1
 C13 <= 1
 C14 <= 1
 C15 <= 1
 z_P01 = 1
 z_P02 <= 1
 z_P03 <= 1
 z_P04 <= 1
 z_P05 <= 1
 z_P06 <= 1
 z_P07 <= 1
 z_P08 <= 1
 z_P09 <= 1
 z_P10 <= 1
 z_P11 <= 1
 z_P12 <= 1
 z_P13 <= 1
 z_P14 <= 1
 z_P15 <= 1
 z_P16 <= 1
 z_P17 <= 1
 z_P18 <= 1
 z_P19 <= 1
 z_P20 = 1
bin
 C01
 C02
 C03
 C04
 C05
 C06
 C07
 C08
 C09
 C10
 C11
 C12
 C13
 C14
 C15
 z_P02
 z_P03
 z_P04
 z_P05
 z_P06
 z_P07
 z_P08
 z_P09
 z_P10
 z_P11
 z_P12
 z_P13
 z_P14
 z_P15
 z_P16
 z_P17
 z_P18
 z_P19
gen
 z_P01
 z_P20
semi
end
