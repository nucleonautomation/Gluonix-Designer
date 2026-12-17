"""WebGL 2 scene renderer. Buffer identities are stable across camera frames."""

JS = r"""
function initScene(canvas){
 const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 if(!gl)throw Error("WebGL 2 unavailable");
 function link(vertex,fragment){
   const p=gl.createProgram();
   for(const [type,text] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
     const shader=gl.createShader(type);
     gl.shaderSource(shader,'#version 300 es\nprecision highp float;\n'+text);
     gl.compileShader(shader);
     if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
     gl.attachShader(p,shader);gl.deleteShader(shader)
   }
   gl.linkProgram(p);
   if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
   return p
 }
 // Instanced strips preserve stroke width on GPUs that limit lines to one pixel.
 const program=link(`
 layout(location=0) in vec3 point;
 layout(location=1) in vec4 color;
 layout(location=2) in vec2 uv;
 layout(location=3) in vec3 normal;
 layout(location=4) in vec3 endpoint;
 layout(location=5) in vec4 endColor;
 layout(location=6) in vec2 corner;
 uniform mat4 matrix;
 uniform mat3 normalMatrix;
 uniform vec2 stroke;
 uniform float size;
 out vec4 tint;
 out vec2 tex;
 out vec3 lighting;
 void main(){
    vec4 a=matrix*vec4(point,1.0);
    tint=color;
    if(stroke.x>0.0){
       vec4 b=matrix*vec4(endpoint,1.0);
       vec2 delta=b.xy/b.w-a.xy/a.w;
       float span=max(length(delta),0.00001);
       vec2 offset=vec2(-delta.y,delta.x)/span*stroke;
       vec2 tip=delta/span*max(0.0,length(2.0*stroke)-span)*0.25*b.w;
       if(corner.x>0.0){a=b;a.xy+=tip;tint=endColor;}
       else a.xy-=tip;
       a.xy+=corner.y*offset*a.w;
    }
    gl_Position=a;gl_PointSize=size;tex=uv;lighting=normalMatrix*normal;
 }
 `,`
 uniform highp sampler2D glyph;
 uniform bool textured,lit,accumulating;
 in vec4 tint;
 in vec2 tex;
 in vec3 lighting;
 layout(location=0) out vec4 pixel;
 layout(location=1) out vec4 opacity;
 void main(){
    vec4 shade=textured?texture(glyph,tex):tint;
    if(shade.a<=0.0)discard;
    if(lit)shade.rgb*=abs(normalize(lighting).z);
    pixel=accumulating?vec4(shade.rgb*shade.a,shade.a):shade;
    opacity=vec4(shade.a,0.,0.,shade.a);
 }
 `);
 const resolve=link(`
 void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.-1.,0.,1.);
 }
 `,`
 uniform highp sampler2D sum,weights;
 out vec4 color;
 void main(){
    ivec2 p=ivec2(gl_FragCoord.xy);
    vec4 total=texelFetch(sum,p,0);
    color=vec4(total.rgb/max(texelFetch(weights,p,0).r,0.01),1.-total.a);
 }
 `);
 gl.useProgram(resolve);gl.uniform1i(gl.getUniformLocation(resolve,'weights'),1);
 gl.useProgram(program);gl.depthFunc(gl.LEQUAL);
 const quad=gl.createVertexArray(),geometry=gl.createVertexArray();
 gl.bindVertexArray(geometry);
 const strip=gl.createBuffer();
 gl.bindBuffer(gl.ARRAY_BUFFER,strip);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,1,0,-1,1,1,1,-1]),gl.STATIC_DRAW);
 const weighted=gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float');
 let targets;
 function prepare(){
   if(targets&&targets.width===canvas.width&&targets.height===canvas.height)return targets;
   if(targets){
     targets.textures.forEach(t=>gl.deleteTexture(t));
     gl.deleteFramebuffer(targets.scene);gl.deleteFramebuffer(targets.blend);gl.deleteRenderbuffer(targets.depth)
   }
   const depth=gl.createRenderbuffer(),textures=[];
   gl.bindRenderbuffer(gl.RENDERBUFFER,depth);
   gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,canvas.width,canvas.height);
   function framebuffer(formats){
      const f=gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER,f);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
      const layers=formats.map((format,i)=>{
        const t=gl.createTexture();textures.push(t);
        gl.bindTexture(gl.TEXTURE_2D,t);
        gl.texStorage2D(gl.TEXTURE_2D,1,format,canvas.width,canvas.height);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
        gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,t,0);
        return gl.COLOR_ATTACHMENT0+i
      });
      gl.drawBuffers(layers);
      if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('WebGL framebuffer unavailable');
      return f
   }
   const scene=framebuffer([gl.RGBA8]),blend=framebuffer([gl.RGBA16F,gl.RGBA16F]);
   return targets={width:canvas.width,height:canvas.height,scene,blend,depth,textures}
 }
 const loc=k=>gl.getUniformLocation(program,k);
 const buffers=new Map(),textures=new Map();
 const matrix=loc('matrix'),size=loc('size'),textured=loc('textured');
 const stroke=loc('stroke'),lit=loc('lit'),normalMatrix=loc('normalMatrix'),accumulating=loc('accumulating');
 function attr(i,key,len,type,normalized=false,stride=0,offset=0){
   gl.vertexAttribDivisor(i,stride?1:0);
   if(!key){gl.disableVertexAttribArray(i);return}
   let buf=buffers.get(key);
   if(!buf){
     buf=gl.createBuffer();buffers.set(key,buf);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,blobs.get(key),gl.STATIC_DRAW)
   }else gl.bindBuffer(gl.ARRAY_BUFFER,buf);
   gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,len,type,normalized,stride,offset)
 }
 const dummy=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,dummy);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));
 return function([bg,objects]){
   const t=weighted&&objects.some(o=>o.alpha&&!o.overlay)?prepare():null;
   gl.bindFramebuffer(gl.FRAMEBUFFER,t?t.scene:null);
   gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(...bg);gl.depthMask(true);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   const used=new Set();let layer=0,pass=false;
   function changePass(next){
     if(pass===next)return;
     pass=next;
     if(pass){
        gl.bindFramebuffer(gl.FRAMEBUFFER,t.blend);
        gl.clearBufferfv(gl.COLOR,0,[0,0,0,1]);gl.clearBufferfv(gl.COLOR,1,[0,0,0,0]);
        gl.blendFuncSeparate(gl.ONE,gl.ONE,gl.ZERO,gl.ONE_MINUS_SRC_ALPHA);
     }else{
        gl.bindFramebuffer(gl.FRAMEBUFFER,t.scene);
        gl.disable(gl.DEPTH_TEST);
        gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
        gl.useProgram(resolve);gl.bindVertexArray(quad);
        gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,t.textures[2]);
        gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,t.textures[1]);
        gl.drawArrays(gl.TRIANGLES,0,3);
        gl.useProgram(program);gl.bindVertexArray(geometry)
     }
     gl.uniform1i(accumulating,pass)
   }
   for(const o of objects){
      if(layer!==o.layer){changePass(false);gl.depthMask(true);gl.clear(gl.DEPTH_BUFFER_BIT);layer=o.layer}
      changePass(Boolean(t&&o.alpha&&!o.overlay));
      if(o.alpha||o.overlay)gl.enable(gl.BLEND);else gl.disable(gl.BLEND);
      if(!pass)gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
      if(o.overlay)gl.disable(gl.DEPTH_TEST);else gl.enable(gl.DEPTH_TEST);
      gl.depthMask(!o.alpha);
      for(const k of [o.points,o.colors,o.texture,o.uv,o.normals])if(k)used.add(k);
      // Hardware lines follow OpenGL endpoint rules at grid intersections.
      // Expand thicker strokes only, since some GPUs support a single line width.
      const lines=o.mode===gl.LINES && (o.width||1)>1;
      attr(0,o.points,3,gl.FLOAT,false,lines?24:0);
      attr(1,o.colors,4,gl.UNSIGNED_BYTE,true,lines?8:0);
      attr(2,o.uv,2,gl.FLOAT);attr(3,o.normals,3,gl.FLOAT);
      gl.uniform1i(lit,!!o.normals);
      if(o.normals)gl.uniformMatrix3fv(normalMatrix,false,o.normalMatrix);
      if(lines){
        attr(4,o.points,3,gl.FLOAT,false,24,12);
        attr(5,o.colors,4,gl.UNSIGNED_BYTE,true,8,4);
        gl.enableVertexAttribArray(6);gl.bindBuffer(gl.ARRAY_BUFFER,strip);
        gl.vertexAttribPointer(6,2,gl.FLOAT,false,0,0);
        gl.uniform2f(stroke,(o.width||1)/canvas.width,(o.width||1)/canvas.height)
      }else{
        for(const i of [4,5,6])gl.disableVertexAttribArray(i);
        gl.uniform2f(stroke,0,0)
      }
      if(o.solid){gl.vertexAttrib4fv(1,o.solid);gl.vertexAttrib4fv(5,o.solid)}
      gl.uniformMatrix4fv(matrix,false,o.matrix);gl.uniform1f(size,o.size||1);gl.uniform1i(textured,!!o.texture);
      if(o.texture){
         let t=textures.get(o.texture);
         if(!t){
           t=gl.createTexture();textures.set(o.texture,t);gl.bindTexture(gl.TEXTURE_2D,t);
           gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
           gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,o.shape[1],o.shape[0],0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(blobs.get(o.texture)))
         }else gl.bindTexture(gl.TEXTURE_2D,t)
      }else gl.bindTexture(gl.TEXTURE_2D,dummy);
      if(lines)gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,o.count/2);
      else gl.drawArrays(o.mode,0,o.count)
   }
   changePass(false);
   if(t){
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
      gl.blitFramebuffer(0,0,t.width,t.height,0,0,t.width,t.height,gl.COLOR_BUFFER_BIT,gl.NEAREST);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null)
   }
   for(const [h,b] of buffers)if(!used.has(h)){gl.deleteBuffer(b);buffers.delete(h)}
   for(const [h,t] of textures)if(!used.has(h)){gl.deleteTexture(t);textures.delete(h)}
 }
}
function renderScene(n,d){
 let c=n.gl;
 const [width,height]=d.framebuffer||d.r.slice(2);
 if(c.width!==width)c.width=width;
 if(c.height!==height)c.height=height;
 if(!n.draw){
   n.draw=initScene(c);
   c.onwebglcontextlost=e=>e.preventDefault();
   c.onwebglcontextrestored=()=>{n.draw=initScene(c);n.draw(n.data.scene)}
 }
 n.draw(d.scene)
 if(!n.initialFrame&&width>0&&height>0){
   const gl=c.getContext('webgl2');
   if(!gl.isContextLost()&&gl.getError()===gl.NO_ERROR){
     n.initialFrame=true;
     send({k:'frameReady',id:+n.dataset.id})
   }
 }
}
"""
