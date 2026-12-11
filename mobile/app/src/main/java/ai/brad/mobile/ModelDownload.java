package ai.brad.mobile;

import android.content.Context;
import android.net.Uri;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.util.Locale;
import javax.net.ssl.HttpsURLConnection;
import java.util.function.IntConsumer;
import java.util.function.BooleanSupplier;

/** Explicit one-time download; no model inference or user data sent online. */
final class ModelDownload {
    static final String NAME="Qwen2.5 1.5B Instruct · INT8";
    static final String URL="https://huggingface.co/litert-community/Qwen2.5-1.5B-Instruct/resolve/19edb84c69a0212f29a6ef17ba0d6f278b6a1614/Qwen2.5-1.5B-Instruct_multi-prefill-seq_q8_ekv4096.litertlm";
    static final String SHA="faa60663b333290c1496c499828b21d3e3254a788cacd8cce917ce0f761a2dc9";
    private static final long MAX=1900000000L;
    static void install(Context ctx,IntConsumer progress,BooleanSupplier cancel)throws Exception{
        if(!BuildConfig.LAN_ENABLED)throw new IOException("This edition has no internet permission. Import a local model.");
        if(ctx.getFilesDir().getUsableSpace()<MAX+128*1024*1024L)throw new IOException("Free at least 2 GB of storage before installing.");
        File temp=File.createTempFile("brad-download-",".part",ctx.getFilesDir());
        HttpsURLConnection c=null;
        try{
            URL url=new URL(URL);
            for(int i=0;i<6;i++){
                if(cancel.getAsBoolean())throw new InterruptedIOException("Installation cancelled");
                if(!url.getProtocol().equals("https")||url.getUserInfo()!=null)throw new IOException("Unsafe download redirect");
                c=(HttpsURLConnection)url.openConnection(Proxy.NO_PROXY);
                c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(30000);
                c.setRequestProperty("Accept-Encoding","identity");
                int status=c.getResponseCode();
                if(status==301||status==302||status==303||status==307||status==308){
                    String next=c.getHeaderField("Location");c.disconnect();c=null;
                    if(next==null)throw new IOException("Missing redirect");
                    url=new URL(url,next);continue;
                }
                if(status!=200)throw new IOException("Model server HTTP "+status);
                break;
            }
            if(c==null)throw new IOException("Too many redirects");
            long size=c.getContentLengthLong(),count=0;
            if(size>MAX)throw new IOException("Unexpected model size");
            MessageDigest sha=MessageDigest.getInstance("SHA-256");
            int previous=-1;
            try(InputStream in=c.getInputStream(); FileOutputStream out=new FileOutputStream(temp)){
                byte[] b=new byte[1024*1024];int n;
                while((n=in.read(b))!=-1){
                    if(cancel.getAsBoolean())throw new InterruptedIOException("Installation cancelled");
                    count+=n;if(count>MAX)throw new IOException("Model exceeds size limit");
                    if(ctx.getFilesDir().getUsableSpace()<n+32*1024*1024L)throw new IOException("Storage full");
                    sha.update(b,0,n);out.write(b,0,n);
                    int p=(int)Math.min(99,count*100/Math.max(1,size>0?size:1600000000L));
                    if(p!=previous){previous=p;progress.accept(p);}
                }
                out.getFD().sync();
            }
            StringBuilder digest=new StringBuilder();
            for(byte b:sha.digest())digest.append(String.format(Locale.ROOT,"%02x",b&255));
            if(!SHA.equals(digest.toString()))throw new IOException("Model checksum mismatch. Previous model preserved.");
            if(cancel.getAsBoolean())throw new InterruptedIOException("Installation cancelled");
            android.system.Os.rename(temp.getAbsolutePath(),new File(ctx.getFilesDir(),"brad-phone.litertlm").getAbsolutePath());
            progress.accept(100);
        }finally{if(c!=null)c.disconnect();temp.delete();}
    }
}
