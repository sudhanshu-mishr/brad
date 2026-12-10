package ai.brad.mobile;

import org.json.JSONObject;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.cert.*;
import javax.net.ssl.*;

final class Pairing {
    final String ip, token, pin;
    private final SSLContext tls;

    Pairing(String code) throws Exception {
        JSONObject data=new JSONObject(code.trim());
        if(data.getInt("v")!=1) throw new IllegalArgumentException("Unsupported pairing code");
        ip=data.getString("ip");
        pin=data.getString("pin").toLowerCase(java.util.Locale.ROOT);
        token=data.getString("token");
        if(!privateIp(ip)||!pin.matches("[a-f0-9]{64}")||!token.matches("[A-Za-z0-9_-]{43}")) throw new IllegalArgumentException("Invalid private-network pairing code");
        final byte[] expected=new byte[32];
        for(int i=0;i<32;i++) expected[i]=(byte)Integer.parseInt(pin.substring(i*2,i*2+2),16);
        X509TrustManager trust=new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] chain,String type) throws CertificateException {throw new CertificateException("Client certificates not supported");}
            public void checkServerTrusted(X509Certificate[] chain,String type) throws CertificateException {
                if(chain==null||chain.length!=1) throw new CertificateException("Unexpected certificate chain");
                try{
                    chain[0].checkValidity();
                    byte[] actual=MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded());
                    if(!MessageDigest.isEqual(expected,actual)) throw new CertificateException("PC certificate changed. Pair again.");
                }catch(GeneralSecurityException ex){throw new CertificateException(ex);}
            }
        };
        tls=SSLContext.getInstance("TLS");tls.init(null,new TrustManager[]{trust},new SecureRandom());
    }
    static boolean privateIp(String ip){
        if(!ip.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}"))return false;
        String[] parts=ip.split("\\.");
        int[] v=new int[4];
        for(int i=0;i<4;i++){v[i]=Integer.parseInt(parts[i]);if(v[i]>255||!parts[i].equals(Integer.toString(v[i])))return false;}
        return v[0]==10||(v[0]==172&&v[1]>=16&&v[1]<=31)||(v[0]==192&&v[1]==168);
    }
    private HttpsURLConnection connect(String path,byte[] body,String type) throws Exception{
        URL url=new URL("https://"+ip+":8444"+path);
        HttpsURLConnection c=(HttpsURLConnection)url.openConnection(Proxy.NO_PROXY);
        c.setSSLSocketFactory(tls.getSocketFactory()); // Keep the platform's default hostname verification.
        c.setInstanceFollowRedirects(false);c.setConnectTimeout(5000);c.setReadTimeout(330000);
        c.setRequestProperty("Authorization","Bearer "+token);
        c.setRequestProperty("Accept","application/json, application/octet-stream");
        try{
            if(body!=null){c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type",type);c.setFixedLengthStreamingMode(body.length);try(OutputStream out=c.getOutputStream()){out.write(body);}}
            int status=c.getResponseCode();
            if(status!=200)throw new IOException("PC returned HTTP "+status+". Check pairing or PC service.");
            return c;
        }catch(Exception e){c.disconnect();throw e;}
    }
    JSONObject request(String path,byte[] body,String type)throws Exception{
        HttpsURLConnection c=connect(path,body,type);
        try(InputStream in=c.getInputStream()){
            ByteArrayOutputStream out=new ByteArrayOutputStream();copy(in,out,1024*1024);
            return new JSONObject(out.toString("UTF-8"));
        }finally{c.disconnect();}
    }
    void download(String path,OutputStream out)throws Exception{
        HttpsURLConnection c=connect("/v1/file?p="+URLEncoder.encode(path,"UTF-8"),null,null);
        try(InputStream in=c.getInputStream()){copy(in,out,25L*1024*1024);}finally{c.disconnect();}
    }
    static void copy(InputStream in,OutputStream out,long max)throws IOException{
        byte[] buffer=new byte[16384];int n;long total=0;
        while((n=in.read(buffer))!=-1){total+=n;if(total>max)throw new IOException("Transfer exceeds size limit");out.write(buffer,0,n);}
    }
    JSONObject chat(String prompt)throws Exception{
        return request("/v1/chat",new JSONObject().put("prompt",prompt).toString().getBytes(StandardCharsets.UTF_8),"application/json");
    }
}
