#version 330 compatibility
in vec2 uv;
uniform sampler2D colortex0,colortex1,colortex2,colortex3,colortex5;
#define RGBA16F 1
const int colortex1Format=RGBA16F;
const vec4 colortex1ClearColor = vec4(0.0, 0.0, 0.0, 0.0);
const vec4 colortex2ClearColor = vec4(0.0, 0.0, 0.0, 0.0);
const int colortex3Format = RGBA16F;
const vec4 colortex3ClearColor = vec4(0.0, 0.0, 0.0, 0.0);
const bool colortex3MipmapEnabled = true;
const bool colortex1MipmapEnabled = true;
const bool colortex5MipmapEnabled = true;
/* DRAWBUFFERS:0 */
void main(){
    vec3 c=textureLod(colortex0,uv,0.).rgb;
    vec3 water=texture(colortex2,uv).rgb;
    if(water.r>.001){
        vec2 hit=uv+(water.gb-.5)*vec2(.006,.013);
        vec3 reflection=mix(textureLod(colortex1,hit,0.).rgb,textureLod(colortex1,hit,2.).rgb,.48);
        c+=reflection*water.r*.25;
    }
    vec3 bloom=vec3(0.);
    for(int i=1;i<=5;i++){
        vec3 lamps=textureLod(colortex5,uv,float(i+1)).rgb;
        bloom+=lamps*vec3(.32,.246,.15);
        bloom+=textureLod(colortex3,uv,float(i)).rgb*.24;

    }
    gl_FragData[0]=vec4(c+bloom*vec3(1.,.96,.95),1.);
}
