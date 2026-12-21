#version 330 compatibility
out vec2 vertexUV, vertexLight;
out vec4 vertexTint;
void main(){
    vertexUV=(gl_TextureMatrix[0]*gl_MultiTexCoord0).xy;
    vertexLight=gl_MultiTexCoord1.xy/240.;
    vertexTint=gl_Color;
    gl_Position=ftransform();
}
