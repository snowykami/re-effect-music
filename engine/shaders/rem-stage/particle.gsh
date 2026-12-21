#version 330 compatibility
layout(triangles) in;
layout(triangle_strip,max_vertices=6) out;
in vec2 vertexUV[], vertexLight[];
in vec4 vertexTint[];
out vec2 uv, lm;
out vec4 tint;
flat out int mirror;
uniform mat4 gbufferProjectionInverse,gbufferModelViewInverse,gbufferModelView,gbufferProjection;
uniform vec3 cameraPosition;
const float sea=-.112;
void main(){
    bool rem=vertexLight[0].x>.97 && abs(vertexLight[0].y-.93333)<.02;
    vec4 reflected[3];
    for(int i=0;i<3;i++){
        gl_Position=gl_in[i].gl_Position;
        uv=vertexUV[i];
        lm=vertexLight[i];
        tint=vertexTint[i];
        mirror=0;
        EmitVertex();
    }
    EndPrimitive();
    if(!rem || cameraPosition.y<=sea) return;
    float surface=sea-cameraPosition.y;
    for(int i=0;i<3;i++){
        // 翻转粒子，深度取镜像视线和水面的交点。
        vec4 p=gbufferModelViewInverse*gbufferProjectionInverse*gl_in[i].gl_Position;
        vec3 pos=p.xyz/p.w;
        pos.y=2.*surface-pos.y;
        if(pos.y>surface+.02) return;
        pos*=(surface+.04)/pos.y;
        reflected[i]=gbufferProjection*gbufferModelView*vec4(pos,1.);
    }
    // 俯拍时广告牌翻转后的绕序随视角改变，避免背面剔除误删倒影。
    mat3 winding=mat3(reflected[0].xyw,reflected[1].xyw,reflected[2].xyw);
    bool reverse=determinant(winding)<0.;
    for(int j=0;j<3;j++){
        int i=reverse?2-j:j;
        gl_Position=reflected[i];
        uv=vertexUV[i];
        lm=vertexLight[i];
        tint=vertexTint[i];
        mirror=1;
        EmitVertex();
    }
    EndPrimitive();
}
