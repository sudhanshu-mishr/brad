package ai.brad.mobile;

import android.content.Context;
import android.net.Uri;
import java.io.*;
import java.security.MessageDigest;
import java.util.Locale;

final class ModelImport {
    private static final long MIN=10L*1024*1024, MAX=3L*1024*1024*1024;
    private static final byte[] ZIP_HEADER={(byte)0x50,(byte)0x4b,(byte)0x03,(byte)0x04};
    private ModelImport(){}
    // Import explicit, trusted model files, never fetch a model URL.
    static String install(Context ctx,Uri uri,String expectedHash)throws Exception{
        if(expectedHash!=null&&!expectedHash.isBlank()&&!expectedHash.matches("(?i)[a-f0-9]{64}"))
            throw new IllegalArgumentException("Expected SHA-256 must have 64 hexadecimal characters");
        File target=new File(ctx.getFilesDir(),"brad-phone.litertlm");
        File temp=File.createTempFile("brad-model-",".part",ctx.getFilesDir());
        MessageDigest sha=MessageDigest.getInstance("SHA-256");
        long count=0;
        try{
            try(InputStream in=ctx.getContentResolver().openInputStream(uri); FileOutputStream out=new FileOutputStream(temp)){
                if(in==null)throw new IOException("Cannot read the selected model");
                byte[] b=new byte[1024*1024];int n;
                while((n=in.read(b))!=-1){
                    if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("Import interrupted");
                    if(n==0)continue;
                    count+=n;
                    if(count>MAX)throw new IOException("Model exceeds the 3 GiB import limit");
                    if(ctx.getFilesDir().getUsableSpace()<n+32L*1024*1024)throw new IOException("Insufficient local storage");
                    sha.update(b,0,n);out.write(b,0,n);
                }
                out.getFD().sync();
            }
            if(count<MIN)throw new IOException("Model too small. Select a complete .litertlm file.");
            // The runtime validates the actual LiteRT-LM container on initialization.
            StringBuilder digest=new StringBuilder();
            for(byte b:sha.digest())digest.append(String.format(Locale.ROOT,"%02x",b&255));
            String hash=digest.toString();
            if(expectedHash!=null&&!expectedHash.isBlank()&&!hash.equalsIgnoreCase(expectedHash))
                throw new IOException("Model checksum mismatch; previous model preserved");
            android.system.Os.rename(temp.getAbsolutePath(),target.getAbsolutePath());
            return hash;
        }finally{temp.delete();}
    }
}
