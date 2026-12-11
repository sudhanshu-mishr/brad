package ai.brad.mobile;

import android.content.Context;
import java.io.*;
import java.net.*;
import java.nio.channels.FileLock;
import java.nio.channels.OverlappingFileLockException;
import java.security.MessageDigest;
import java.util.Locale;
import java.util.function.IntConsumer;
import java.util.function.BooleanSupplier;
import java.util.regex.*;
import javax.net.ssl.HttpsURLConnection;

/** Explicit, resumable, checksum-verified setup. No inference or prompt uploads. */
final class ModelDownload {
    static final String NAME="Qwen2.5 1.5B Instruct · INT8";
    static final String URL="https://huggingface.co/litert-community/Qwen2.5-1.5B-Instruct/resolve/19edb84c69a0212f29a6ef17ba0d6f278b6a1614/Qwen2.5-1.5B-Instruct_multi-prefill-seq_q8_ekv4096.litertlm";
    static final String SHA="faa60663b333290c1496c499828b21d3e3254a788cacd8cce917ce0f761a2dc9";
    private static final long MAX=1900000000L;
    private static void check(BooleanSupplier cancel)throws IOException{
        if(cancel.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedIOException("Setup paused. Resume from Model when ready.");
    }
    private static String hex(byte[] bytes){
        StringBuilder s=new StringBuilder();for(byte b:bytes)s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();
    }
    private static MessageDigest digest(File file,BooleanSupplier cancel)throws Exception{
        MessageDigest sha=MessageDigest.getInstance("SHA-256");
        if(file.isFile())try(InputStream in=new FileInputStream(file)){
            byte[] b=new byte[1024*1024];int n;
            while((n=in.read(b))!=-1){check(cancel);sha.update(b,0,n);}
        }
        return sha;
    }
    static void install(Context ctx,IntConsumer progress,BooleanSupplier cancel)throws Exception{
        if(!BuildConfig.LAN_ENABLED)throw new IOException("This edition has no internet permission. Import a local model.");
        File dir=ctx.getFilesDir(),part=new File(dir,"brad-qwen-"+SHA.substring(0,12)+".part"),target=new File(dir,"brad-phone.litertlm");
        try(RandomAccessFile guard=new RandomAccessFile(new File(dir,"brad-model.lock"),"rw")){
            FileLock lock;
            try{lock=guard.getChannel().tryLock();}catch(OverlappingFileLockException e){throw new IOException("A model setup is already running.");}
            if(lock==null)throw new IOException("A model setup is already running.");
            try(FileLock held=lock){
                if(part.length()>MAX){if(!part.delete())throw new IOException("Cannot remove invalid partial file");}
                long offset=part.length();
                if(offset>0&&SHA.equals(hex(digest(part,cancel).digest()))){
                    check(cancel);android.system.Os.rename(part.getAbsolutePath(),target.getAbsolutePath());progress.accept(100);return;
                }
                if(dir.getUsableSpace()<MAX-offset+128*1024*1024L)throw new IOException("Free more phone storage before setup.");
                HttpsURLConnection c=null;
                try{
                    URL url=new URL(URL);
                    for(int i=0;i<6;i++){
                        check(cancel);
                        if(!url.getProtocol().equals("https")||url.getUserInfo()!=null)throw new IOException("Unsafe model redirect");
                        c=(HttpsURLConnection)url.openConnection(Proxy.NO_PROXY);
                        c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(30000);
                        c.setRequestProperty("Accept-Encoding","identity");
                        if(offset>0)c.setRequestProperty("Range","bytes="+offset+"-");
                        int status=c.getResponseCode();
                        if(status==301||status==302||status==303||status==307||status==308){
                            String next=c.getHeaderField("Location");c.disconnect();c=null;
                            if(next==null)throw new IOException("Missing redirect");
                            url=new URL(url,next);continue;
                        }
                        if(status==416){if(part.exists()&&!part.delete())throw new IOException("Cannot reset partial file");throw new IOException("Previous partial file reset. Tap Install again.");}
                        if(status!=200&&status!=206)throw new IOException("Model server HTTP "+status);
                        break;
                    }
                    if(c==null)throw new IOException("Too many redirects");
                    long size=c.getContentLengthLong(),total=size;
                    boolean append=c.getResponseCode()==206;
                    if(append){
                        Matcher range=Pattern.compile("bytes (\\d+)-(\\d+)/(\\d+)").matcher(String.valueOf(c.getHeaderField("Content-Range")));
                        if(!range.matches())throw new IOException("Invalid resume range");
                        long start=Long.parseLong(range.group(1)),end=Long.parseLong(range.group(2));
                        total=Long.parseLong(range.group(3));
                        if(start!=offset||end<start||end>=total||total>MAX||(size>=0&&size!=end-start+1))throw new IOException("Unexpected resume range");
                    }else{offset=0;if(dir.getUsableSpace()+part.length()<MAX+128*1024*1024L)throw new IOException("Not enough space to restart download");}
                    if(total>MAX)throw new IOException("Unexpected model size");
                    MessageDigest sha=append?digest(part,cancel):MessageDigest.getInstance("SHA-256");
                    long count=offset;
                    int previous=-1;
                    try(InputStream in=c.getInputStream();FileOutputStream out=new FileOutputStream(part,append)){
                        byte[] b=new byte[1024*1024];int n;
                        while((n=in.read(b))!=-1){
                            check(cancel);if(n==0)continue;
                            count+=n;if(count>MAX){throw new IOException("Model exceeds size limit");}
                            if(dir.getUsableSpace()<n+32*1024*1024L)throw new IOException("Storage full");
                            sha.update(b,0,n);out.write(b,0,n);
                            int p=(int)Math.min(99,count*100/Math.max(1,total>0?total:1600000000L));
                            if(p!=previous){previous=p;progress.accept(p);}
                        }
                        out.getFD().sync();
                    }
                    if(total>0&&count!=total)throw new IOException("Download incomplete. Resume setup.");
                    if(!SHA.equals(hex(sha.digest()))){
                        if(!part.delete())throw new IOException("Checksum mismatch; remove invalid partial in app storage.");
                        throw new IOException("Model checksum mismatch. Previous model preserved. Retry setup.");
                    }
                    check(cancel);
                    android.system.Os.rename(part.getAbsolutePath(),target.getAbsolutePath());progress.accept(100);
                }finally{if(c!=null)c.disconnect();}
            }
        }
    }
}
