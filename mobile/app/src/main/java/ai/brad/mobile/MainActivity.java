package ai.brad.mobile;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.*;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.speech.*;
import android.speech.tts.*;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.net.URLEncoder;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.*;

public class MainActivity extends Activity {
    private static final int BG=0xff0b1018,PANEL=0xff151e2b,ACCENT=0xff86ebd2,FG=0xffe3edf6,MUTED=0xff9cb1c4;
    private static final int MIC=10,OPEN=11,SAVE=12;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private final ArrayList<Button> controls=new ArrayList<>();
    private LinearLayout body,chat,files;
    private ScrollView scroll;
    private EditText input;
    private TextView status,badge;
    private Pairing pc;
    private boolean busy,pcVoice;
    private volatile boolean foreground=true;
    private volatile boolean recording;
    private SpeechRecognizer recognizer;
    private TextToSpeech tts;
    private boolean ttsReady;
    private String lastReply="";
    private String folder=".";
    private String downloadPath,downloadName;
    private Pairing downloadPair;
    private final String PREF="brad-notes";

    interface Job { Object run() throws Exception; }
    interface Result { void accept(Object o) throws Exception; }

    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().getDecorView().setSystemUiVisibility(0);
        body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);body.setPadding(dp(18),dp(14),dp(18),dp(12));body.setBackgroundColor(BG);
        if(Build.VERSION.SDK_INT>=35) body.setOnApplyWindowInsetsListener((v,insets)->{
            android.graphics.Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.ime());
            v.setPadding(dp(18),dp(14)+bars.top,dp(18),dp(12)+bars.bottom);return insets;
        });
        setContentView(body);
        TextView title=text("B R A D",28,ACCENT);title.setTypeface(null,Typeface.BOLD);body.addView(title);
        badge=text("PHONE ONLY · LOCAL COMMANDS",11,MUTED);body.addView(badge);
        LinearLayout row=row();button(row,"Pair PC",this::pair);button(row,"Disconnect",this::disconnect);button(row,"New chat",()->{chat.removeAllViews();say("Namaste. What can I do for you?");});body.addView(row);
        scroll=new ScrollView(this);chat=new LinearLayout(this);chat.setOrientation(LinearLayout.VERTICAL);scroll.addView(chat);body.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        files=new LinearLayout(this);files.setOrientation(LinearLayout.VERTICAL);files.setVisibility(View.GONE);chat.addView(files);
        LinearLayout tools=row();button(tools,"PC files",()->list("."));button(tools,"Phone files",this::pickFile);button(tools,"Notes",this::showNotes);body.addView(tools);
        input=new EditText(this);input.setTextColor(FG);input.setHintTextColor(MUTED);input.setHint("Ask or command BRAD…");input.setTextSize(15);input.setMinLines(2);input.setMaxLines(4);input.setBackground(round(PANEL));input.setPadding(dp(12),dp(8),dp(12),dp(8));body.addView(input,new LinearLayout.LayoutParams(-1,-2));
        LinearLayout actions=row();button(actions,"Local mic",()->voice(false));button(actions,"SARA / PC",()->voice(true));button(actions,"Send",this::send);body.addView(actions);
        LinearLayout extra=row();button(extra,"Speak reply",this::speak);button(extra,"Stop voice",this::stopVoice);body.addView(extra);
        status=text("Offline commands ready",12,MUTED);body.addView(status);
        say("Namaste! I can save notes, open phone documents, show the time, open settings and connect to BRAD on your PC. Pair your PC for full local AI and SARA Hinglish recognition.");
        tts=new TextToSpeech(this,result->{ttsReady=result==TextToSpeech.SUCCESS;});
    }
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private GradientDrawable round(int color){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(12));return d;}
    private TextView text(String value,int sp,int color){TextView t=new TextView(this);t.setText(value);t.setTextColor(color);t.setTextSize(sp);t.setPadding(0,dp(4),0,dp(4));t.setTextIsSelectable(true);return t;}
    private LinearLayout row(){LinearLayout r=new LinearLayout(this);r.setOrientation(LinearLayout.HORIZONTAL);return r;}
    private void button(LinearLayout parent,String name,Runnable action){
        Button b=new Button(this);b.setText(name);b.setTextSize(12);b.setAllCaps(false);b.setTextColor(FG);b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(PANEL));b.setOnClickListener(v->action.run());
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(dp(2),dp(3),dp(2),dp(3));parent.addView(b,p);
        if(!name.equals("Stop voice"))controls.add(b);
    }
    private void log(String who,String value){
        TextView label=text(who,11,who.equals("YOU")?0xffb9d1ff:ACCENT);label.setTypeface(null,Typeface.BOLD);chat.addView(label);
        TextView bubble=text(value,15,FG);bubble.setBackground(round(PANEL));bubble.setPadding(dp(12),dp(9),dp(12),dp(9));chat.addView(bubble);
        while(chat.getChildCount()>120)chat.removeViewAt(0);
        scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
    }
    private void say(String value){lastReply=value;log("BRAD",value);}
    private void setBusy(boolean value,String label){busy=value;for(Button b:controls)b.setEnabled(!value);input.setEnabled(!value);status.setText(label);}
    private void job(String label,Job task,Result result){
        if(busy)return;setBusy(true,label);
        worker.execute(()->{
            try{Object value=task.run();runOnUiThread(()->{
                if(isDestroyed())return;setBusy(false,"Ready");
                if(!foreground)return;
                try{result.accept(value);}catch(Exception e){status.setText("Error: "+e.getMessage());}
            });}
            catch(Exception e){runOnUiThread(()->{if(!isDestroyed()){setBusy(false,"Operation failed");if(foreground)log("SYSTEM",String.valueOf(e.getMessage()));}});}
        });
    }
    private void pair(){
        EditText code=new EditText(this);code.setTextSize(12);code.setHint("Paste pairing JSON from your PC");code.setMinLines(3);
        new AlertDialog.Builder(this).setTitle("Pair on private Wi-Fi").setMessage("On your PC run: bash start-mobile.sh --ip YOUR_PRIVATE_IP. Copy the code only from your own PC. Both devices must be on the same trusted network.")
            .setView(code).setNegativeButton("Cancel",null).setPositiveButton("Connect",(dialog,which)->{
                try{
                    Pairing candidate=new Pairing(code.getText().toString());
                    job("Checking pinned PC certificate…",()->candidate.request("/v1/status",null,null),o->{pc=candidate;badge.setText("PAIRED · "+pc.ip+" · LOCAL LAN");say("Connected to "+pc.ip+". AI and SARA run on your PC.");});
                }catch(Exception ex){status.setText("Invalid pairing code");}
            }).show();
    }
    private void disconnect(){pc=null;downloadPair=null;downloadName=null;downloadPath=null;badge.setText("PHONE ONLY · LOCAL COMMANDS");status.setText("Disconnected. Local notes and phone files still available.");}
    private void send(){
        if(busy)return;
        String q=input.getText().toString().trim();if(q.isEmpty())return;
        if(q.length()>4000){status.setText("Maximum 4,000 characters");return;}
        input.setText("");log("YOU",q);
        if(local(q))return;
        if(pc==null){input.setText(q);say("Phone-only mode supports local commands. Pair your PC for open-ended AI questions. A standalone phone LLM is not bundled yet.");return;}
        Pairing session=pc;
        job("Thinking locally on your PC…",()->session.chat(q),o->say(((JSONObject)o).getString("reply")));
    }
    private boolean local(String command){
        String p=command.toLowerCase(Locale.ROOT).trim().replaceAll("[.!?]+$","");
        if(Arrays.asList("time","what time is it","time batao","samay batao").contains(p)){say(new SimpleDateFormat("EEEE, HH:mm",Locale.getDefault()).format(new Date()));return true;}
        if(Arrays.asList("open settings","settings kholo").contains(p)){launch(new Intent(Settings.ACTION_SETTINGS));return true;}
        if(Arrays.asList("open files","phone files","files dikhao").contains(p)){pickFile();return true;}
        if(Arrays.asList("show notes","notes dikhao").contains(p)){showNotes();return true;}
        if(Arrays.asList("pc files","computer files").contains(p)){list(".");return true;}
        Matcher note=Pattern.compile("^(?:remember |note |yaad rakhna )(.+)$",Pattern.CASE_INSENSITIVE|Pattern.DOTALL).matcher(command);
        if(note.matches()){
            String value=note.group(1).trim();
            new AlertDialog.Builder(this).setTitle("Save private note?").setMessage(value).setNegativeButton("Cancel",null).setPositiveButton("Save",(d,w)->{
                try{
                    JSONArray notes=notes();JSONArray next=new JSONArray();
                    for(int i=Math.max(0,notes.length()-99);i<notes.length();i++)next.put(notes.getString(i));
                    next.put(value);getSharedPreferences(PREF,MODE_PRIVATE).edit().putString("notes",next.toString()).apply();say("Saved on this phone.");
                }catch(JSONException e){status.setText("Could not save note");}
            }).show();return true;
        }
        Matcher search=Pattern.compile("^(?:search for |google search )(.+)$",Pattern.CASE_INSENSITIVE).matcher(command);
        if(search.matches()){
            String query=search.group(1);
            new AlertDialog.Builder(this).setTitle("Open Google?").setMessage("This sends your query to Google if connected:\n"+query).setNegativeButton("Cancel",null).setPositiveButton("Open",(d,w)->launch(new Intent(Intent.ACTION_VIEW,Uri.parse("https://www.google.com/search?q="+Uri.encode(query))))).show();return true;
        }
        return false;
    }
    private JSONArray notes(){try{return new JSONArray(getSharedPreferences(PREF,MODE_PRIVATE).getString("notes","[]"));}catch(JSONException e){return new JSONArray();}}
    private void showNotes(){
        JSONArray a=notes();StringBuilder s=new StringBuilder();for(int i=0;i<a.length();i++)s.append(i+1).append(". ").append(a.optString(i)).append("\n\n");
        new AlertDialog.Builder(this).setTitle("Phone-only notes").setMessage(s.length()==0?"No saved notes":s.toString()).setPositiveButton("Close",null).setNeutralButton("Clear all",(d,w)->new AlertDialog.Builder(this).setTitle("Delete all phone notes?").setNegativeButton("Cancel",null).setPositiveButton("Delete",(x,y)->{getSharedPreferences(PREF,MODE_PRIVATE).edit().remove("notes").apply();status.setText("Notes cleared");}).show()).show();
    }
    private void launch(Intent intent){try{startActivity(intent);}catch(ActivityNotFoundException e){status.setText("No compatible app installed");}}
    private void pickFile(){
        Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT);intent.setType("*/*");intent.addCategory(Intent.CATEGORY_OPENABLE);
        try{startActivityForResult(intent,OPEN);}catch(ActivityNotFoundException e){status.setText("Document picker unavailable");}
    }
    private void list(String path){
        if(pc==null){status.setText("Pair your PC first");return;}
        Pairing session=pc;
        job("Reading shared folder…",()->session.request("/v1/files?p="+URLEncoder.encode(path,"UTF-8"),null,null),o->{
            JSONObject data=(JSONObject)o;JSONArray entries=data.getJSONArray("entries");folder=path;
            ArrayList<String> labels=new ArrayList<>();ArrayList<JSONObject> items=new ArrayList<>();
            if(!path.equals(".")){labels.add("↑ Parent folder");items.add(null);}
            for(int i=0;i<entries.length();i++){JSONObject item=entries.getJSONObject(i);items.add(item);labels.add((item.getBoolean("directory")?"Folder · ":"File · ")+item.getString("name")+(item.getBoolean("directory")?"":" ("+item.getLong("size")+" bytes)"));}
            if(labels.isEmpty()){status.setText("Folder is empty");return;}
            new AlertDialog.Builder(this).setTitle("PC files · "+path).setItems(labels.toArray(new String[0]),(d,n)->{
                try{
                    JSONObject item=items.get(n);
                    if(item==null){int slash=path.lastIndexOf('/');list(slash<0?".":path.substring(0,slash));return;}
                    if(item.getBoolean("directory"))list(item.getString("path"));
                    else if(item.getBoolean("downloadable"))saveFile(item,session);
                    else status.setText("File exceeds the 25 MiB limit");
                }catch(JSONException e){status.setText("Invalid file entry");}
            }).setNegativeButton("Close",null).show();
        });
    }
    private void saveFile(JSONObject item,Pairing session)throws JSONException{
        downloadPair=session;downloadPath=item.getString("path");downloadName=item.getString("name");
        Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.setType("application/octet-stream");i.addCategory(Intent.CATEGORY_OPENABLE);i.putExtra(Intent.EXTRA_TITLE,downloadName);
        try{startActivityForResult(i,SAVE);}catch(ActivityNotFoundException e){status.setText("Save picker unavailable");}
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(result!=RESULT_OK||data==null||data.getData()==null){if(request==SAVE){downloadPair=null;downloadPath=null;downloadName=null;}return;}
        Uri uri=data.getData();
        if(request==OPEN){
            Intent view=new Intent(Intent.ACTION_VIEW);String mime=getContentResolver().getType(uri);view.setDataAndType(uri,mime==null?"application/octet-stream":mime);view.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);launch(view);
        }else if(request==SAVE&&downloadPair!=null&&downloadPair==pc&&downloadPath!=null){
            Pairing session=downloadPair;String path=downloadPath;downloadPair=null;downloadPath=null;downloadName=null;
            job("Downloading selected file…",()->{
                File temp=File.createTempFile("brad-download-",".tmp",getCacheDir());
                try{
                    try(OutputStream out=new FileOutputStream(temp)){session.download(path,out);}
                    try(InputStream in=new FileInputStream(temp);OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new IOException("Cannot open destination");Pairing.copy(in,out,25L*1024*1024);}
                    return "Saved selected file to your phone.";
                }finally{temp.delete();}
            },o->say((String)o));
        }
    }
    private void voice(boolean sara){
        if(busy)return;
        if(sara&&pc==null){status.setText("Pair your PC to use SARA");return;}
        pcVoice=sara;
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC);return;}
        if(sara){recordSara();return;}
        if(!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){status.setText("No on-device speech recognizer. Use SARA or type.");return;}
        if(recognizer!=null)recognizer.destroy();
        recognizer=SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        recognizer.setRecognitionListener(new RecognitionListener(){
            public void onReadyForSpeech(Bundle p){status.setText("Listening on this phone…");}
            public void onBeginningOfSpeech(){}public void onRmsChanged(float v){}public void onBufferReceived(byte[] b){}public void onEndOfSpeech(){}public void onPartialResults(Bundle b){}public void onEvent(int type,Bundle b){}
            public void onError(int error){setBusy(false,"Local speech unavailable ("+error+"). Install a device language pack or use SARA.");}
            public void onResults(Bundle b){setBusy(false,"Review transcript, then Send");ArrayList<String> list=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);if(list!=null&&!list.isEmpty())input.setText(list.get(0));}
        });
        Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);i.putExtra(RecognizerIntent.EXTRA_LANGUAGE,"en-IN");i.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
        setBusy(true,"Preparing local voice…");
        try{recognizer.startListening(i);}catch(Exception e){setBusy(false,"Local voice unavailable");}
    }
    @Override public void onRequestPermissionsResult(int r,String[] p,int[] grants){
        super.onRequestPermissionsResult(r,p,grants);
        if(r==MIC&&grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED&&foreground)voice(pcVoice);
    }
    private void recordSara(){
        Pairing session=pc;if(session==null)return;
        new AlertDialog.Builder(this).setTitle("SARA Hinglish").setMessage("Record up to 6 seconds. Audio is sent only to your paired PC over encrypted local Wi-Fi for transcription. Review the transcript before sending any command.").setNegativeButton("Cancel",null).setPositiveButton("Record",(d,w)->{
            recording=true;
            job("Listening for up to 6 seconds…",()->{
                int rate=16000, min=AudioRecord.getMinBufferSize(rate,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT);
                if(min<=0)throw new IOException("Microphone format unavailable");
                AudioRecord rec=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,rate,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT,Math.max(min,6400));
                ByteArrayOutputStream out=new ByteArrayOutputStream();
                try{
                    if(rec.getState()!=AudioRecord.STATE_INITIALIZED)throw new IOException("Microphone unavailable");
                    rec.startRecording();byte[] buffer=new byte[3200];
                    while(recording&&foreground&&out.size()<192000){int n=rec.read(buffer,0,Math.min(buffer.length,192000-out.size()));if(n<=0)throw new IOException("Microphone read failed");out.write(buffer,0,n);}
                }finally{recording=false;try{rec.stop();}catch(Exception ignored){}rec.release();}
                if(!foreground||out.size()<11200)throw new IOException("Recording cancelled or too short");
                byte[] audio=out.toByteArray();return session.request("/v1/voice",audio,"application/octet-stream").getString("transcript");
            },o->{input.setText((String)o);status.setText("SARA transcript ready · review then Send");});
        }).show();
    }
    private void stopVoice(){recording=false;if(recognizer!=null){recognizer.cancel();recognizer.destroy();recognizer=null;setBusy(false,"Voice stopped");}if(tts!=null)tts.stop();}
    private void speak(){
        if(!ttsReady||tts==null||lastReply.isEmpty()){status.setText("Offline voice not ready");return;}
        android.speech.tts.Voice selected=null;
        if(tts.getVoices()!=null)for(android.speech.tts.Voice v:tts.getVoices())if(!v.isNetworkConnectionRequired()&&v.getLocale().getLanguage().equals("en")){if(selected==null||v.getLocale().getCountry().equals("IN"))selected=v;}
        if(selected==null){status.setText("Install an offline English voice in Android settings");return;}
        if(tts.setVoice(selected)!=TextToSpeech.SUCCESS){status.setText("Cannot select offline voice");return;}
        tts.speak(lastReply.substring(0,Math.min(3000,lastReply.length())),TextToSpeech.QUEUE_FLUSH,null,"brad");
    }
    @Override protected void onStart(){super.onStart();foreground=true;}
    @Override protected void onStop(){foreground=false;recording=false;if(recognizer!=null){recognizer.cancel();recognizer.destroy();recognizer=null;setBusy(false,"Voice stopped");}if(tts!=null)tts.stop();super.onStop();}
    @Override protected void onDestroy(){recording=false;if(recognizer!=null)recognizer.destroy();if(tts!=null)tts.shutdown();worker.shutdownNow();super.onDestroy();}
}
