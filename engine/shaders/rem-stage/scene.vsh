#version 330 compatibility
// PASS
out vec2 uv, lm;
out vec4 tint;
out vec3 viewPos, normal;
#ifdef TERRAIN
in vec4 mc_Entity;
flat out float lamp;
#endif
#ifdef WATER
in vec4 mc_Entity;
flat out float liquid;
#endif
void main(){
    uv=(gl_TextureMatrix[0]*gl_MultiTexCoord0).xy;
    lm=clamp(((gl_TextureMatrix[1]*gl_MultiTexCoord1).xy-0.03125)*1.066667,0.,1.);
    tint=gl_Color;
    normal=gl_NormalMatrix*gl_Normal;
    viewPos=(gl_ModelViewMatrix*gl_Vertex).xyz;
    gl_Position=ftransform();
#ifdef TERRAIN
    lamp=float(mc_Entity.x==10002.);
#endif
#ifdef WATER
    liquid=float(mc_Entity.x==10001.);
#endif
}
