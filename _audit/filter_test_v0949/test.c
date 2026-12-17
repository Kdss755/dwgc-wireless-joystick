#include <stdio.h>
#include <math.h>
#include "joystick_core.h"
int main(void){float raw[6]={1650,1500,1500,1500,1000,3300}; JsFilter f; js_filter_reset(&f,raw);
 float a=js_alpha_from_tau(3.3f,200.0f); float ge=js_group_delay_ms(a,200.0f); float gm=js_ma_group_delay_ms(200.0f);
 printf("alpha=%.6f gd_ema=%.4f gd_ma=%.4f gd_tot=%.4f\n",a,ge,gm,ge+gm);
 for(int n=0;n<8;n++){raw[0]=(n==0)?1650.0f:2650.0f; js_filter_update(&f,raw,a); printf("n=%d x=%.3f frac=%.4f\n",n,f.x,(f.x-1650.0f)/1000.0f);} return 0;}
