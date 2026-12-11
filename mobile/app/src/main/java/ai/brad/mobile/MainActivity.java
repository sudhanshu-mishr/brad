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
    private static final int BG=0xff080808,PANEL=0xff1a1a1a,ACCENT=0xfff5f5f5,FG=0xffeeeeee,MUTED=0xffa0a0a0;
    private static final int MIC=10,OPEN=11,SAVE=12,MODEL=13;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private final ArrayList<Button> controls=new ArrayList<>();
    private LinearLayout body,chat,files;
    private ScrollView scroll;
    private EditText input;
    private TextView status,badge;
    private Pairing pc;
    private PhoneModel phoneModel;
    private final Handler idleHandler=new Handler(Looper.getMainLooper());
    private volatile boolean discardChat=false;
    private TextView liveReply;
    private boolean streamVoice=false, speakingStream=false;
    private int spokenOffset=0;
    private volatile boolean foreground=true;
    private final Runnable idleRelease=()->{
        if(!foreground&&!worker.isShutdown())worker.execute(()->{
            if(!foreground)try{phoneModel.close();}catch(Exception|LinkageError ignored){}
        });
    };
    private boolean usePc=false;
    private SignalOrb orb;
    private ProgressBar progress;
    private String expectedModelHash="";
    private String pendingPrompt;
    private volatile boolean cancelInstall=false;
    private volatile boolean installing=false;
    private volatile boolean cancelVoice=false;
    private final ArrayDeque<String> recent=new ArrayDeque<>();
    private boolean busy,pcVoice;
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
        phoneModel=new PhoneModel(this);
        streamVoice=getSharedPreferences("brad-performance",MODE_PRIVATE).getBoolean("streamVoice",false);
        getWindow().getDecorView().setSystemUiVisibility(0);
        body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);body.setPadding(dp(18),dp(14),dp(18),dp(12));body.setBackgroundColor(BG);
        if(Build.VERSION.SDK_INT>=35) body.setOnApplyWindowInsetsListener((v,insets)->{
            android.graphics.Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.ime());
            v.setPadding(dp(18),dp(14)+bars.top,dp(18),dp(12)+bars.bottom);return insets;
        });
        setContentView(body);
        LinearLayout header=row();header.setGravity(Gravity.CENTER_VERTICAL);
        orb=new SignalOrb(this);header.addView(orb,new LinearLayout.LayoutParams(dp(62),dp(62)));
        LinearLayout brand=new LinearLayout(this);brand.setOrientation(LinearLayout.VERTICAL);brand.setPadding(dp(9),0,0,0);
        TextView title=text("BRAD",26,ACCENT);title.setTypeface(null,Typeface.BOLD);brand.addView(title);
        badge=text("",11,MUTED);brand.addView(badge);header.addView(brand,new LinearLayout.LayoutParams(0,-2,1));body.addView(header);
        updateBadge();
        LinearLayout row=row();button(row,"Model",this::modelSetup);
        button(row,"Tools",this::toolsMenu);
        button(row,"New chat",()->{chat.removeAllViews();recent.clear();lastReply="";welcome();});body.addView(row);
        scroll=new ScrollView(this);chat=new LinearLayout(this);chat.setOrientation(LinearLayout.VERTICAL);scroll.addView(chat);body.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        files=new LinearLayout(this);files.setOrientation(LinearLayout.VERTICAL);files.setVisibility(View.GONE);chat.addView(files);
        input=new EditText(this);input.setTextColor(FG);input.setHintTextColor(MUTED);input.setHint("Ask anything, or give me a task…");input.setTextSize(15);input.setMinLines(2);input.setMaxLines(4);input.setBackground(round(PANEL));input.setPadding(dp(12),dp(8),dp(12),dp(8));body.addView(input,new LinearLayout.LayoutParams(-1,-2));
        LinearLayout actions=row();button(actions,"Voice",()->voice(false));button(actions,"Agent",this::agentDraft);button(actions,"Send",this::send);
        button(actions,"Stop",()->{cancelInstall=true;cancelVoice=true;discardChat=true;stopVoice();if(installing)status.setText("Pausing model setup…");else if(busy)status.setText("Output stopped · waiting for native task");});body.addView(actions);
        progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);progress.setIndeterminate(true);progress.setVisibility(View.INVISIBLE);body.addView(progress,new LinearLayout.LayoutParams(-1,dp(3)));
        status=text("Ready · no cloud AI",12,MUTED);body.addView(status);
        welcome();
        tts=new TextToSpeech(this,result->{ttsReady=result==TextToSpeech.SUCCESS;});
        if(state!=null){
            expectedModelHash=state.getString("modelHash","");
            input.setText(state.getString("draft",""));
        }
        if(!phoneModel.installed()&&!getPreferences(MODE_PRIVATE).getBoolean("welcomed",false)){
            getPreferences(MODE_PRIVATE).edit().putBoolean("welcomed",true).apply();
            body.post(()->{if(!isFinishing())modelSetup();});
        }
    }
    @Override protected void onSaveInstanceState(Bundle out){
        super.onSaveInstanceState(out);
        out.putString("draft",input.getText().toString().substring(0,Math.min(4000,input.length())));
        out.putString("modelHash",expectedModelHash);
    }
    private void welcome(){
        TextView heading=text("What's on your mind?",27,FG);heading.setTypeface(null,Typeface.BOLD);
        heading.setPadding(dp(8),dp(28),dp(8),dp(8));chat.addView(heading);
        TextView hint=text(phoneModel.installed()?"Ask in English or Hinglish. Your intelligence stays on this device.":"Set up a local model once, then chat without internet. Basic commands, notes and files are already available.",14,MUTED);
        hint.setPadding(dp(8),0,dp(8),dp(16));chat.addView(hint);
        LinearLayout quick=row();button(quick,"Files",this::pickFile);button(quick,"Notes",this::showNotes);chat.addView(quick);
    }
    private void toolsMenu(){
        ArrayList<String> labels=new ArrayList<>();ArrayList<Runnable> tasks=new ArrayList<>();
        labels.add("Phone files");tasks.add(this::pickFile);
        labels.add("Private notes");tasks.add(this::showNotes);
        labels.add("Check local AI / benchmark");tasks.add(this::checkModel);
        labels.add("Performance / accelerator");tasks.add(this::performanceSettings);
        labels.add("Release model memory");tasks.add(this::releaseModel);
        labels.add(streamVoice?"Turn live voice off":"Turn live voice on");tasks.add(()->{streamVoice=!streamVoice;getSharedPreferences("brad-performance",MODE_PRIVATE).edit().putBoolean("streamVoice",streamVoice).apply();if(!streamVoice)stopVoice();status.setText(streamVoice?"Live voice enabled for local chat":"Live voice disabled");});
        labels.add("Speak last reply");tasks.add(this::speak);
        if(BuildConfig.LAN_ENABLED){
            labels.add("Pair / manage devices");tasks.add(this::devices);
            labels.add("Shared PC files");tasks.add(()->list("."));
            labels.add("SARA Hinglish via PC");tasks.add(()->voice(true));
        }
        labels.add("Privacy & local data");tasks.add(this::privacy);
        labels.add("Flag last AI reply");tasks.add(this::flagReply);
        new AlertDialog.Builder(this).setTitle("BRAD tools").setItems(labels.toArray(new String[0]),(d,w)->tasks.get(w).run()).setNegativeButton("Close",null).show();
    }
    private void privacy(){
        String details="BRAD stores imported model weights and explicit notes in app-private storage. Conversation context and PC pairing are held in memory. Microphone capture is opt-in. "+
            (BuildConfig.LAN_ENABLED?"Model setup downloads weights from Hugging Face. PC pairing optionally sends chat, audio or file requests to the selected private PC. Google searches and opened apps have their own policies. ":"This edition does not declare INTERNET permission. ")+
            "Android's keyboard, document providers, speech and voice services are separate software. Reports are saved locally only unless you explicitly export them. No BRAD analytics or account. Delete notes and flags below; uninstall or clear app storage to remove the model and all private data.";
        new AlertDialog.Builder(this).setTitle("Privacy & local data").setMessage(details).setPositiveButton("Close",null)
            .setNeutralButton("Clear notes / flags",(d,w)->new AlertDialog.Builder(this).setTitle("Delete local notes and flags?")
                .setNegativeButton("Cancel",null).setPositiveButton("Delete",(x,y)->{getSharedPreferences(PREF,MODE_PRIVATE).edit().clear().apply();status.setText("Local notes and flags cleared");}).show()).show();
    }
    private void flagReply(){
        if(lastReply.isEmpty()){status.setText("No reply to flag");return;}
        final String flagged=lastReply;
        EditText reason=new EditText(this);reason.setHint("Optional reason");reason.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(500)});
        new AlertDialog.Builder(this).setTitle("Flag AI response").setMessage("Save the selected response and reason privately on this device. This does not send a report to the developer.").setView(reason).setNegativeButton("Cancel",null)
            .setPositiveButton("Save flag",(d,w)->{
                try{
                    JSONArray entries=new JSONArray(getSharedPreferences(PREF,MODE_PRIVATE).getString("flags","[]")),next=new JSONArray();
                    for(int i=Math.max(0,entries.length()-19);i<entries.length();i++)next.put(entries.getJSONObject(i));
                    next.put(new JSONObject().put("reply",flagged.substring(0,Math.min(12000,flagged.length()))).put("reason",reason.getText().toString()));
                    getSharedPreferences(PREF,MODE_PRIVATE).edit().putString("flags",next.toString()).apply();
                    status.setText("Flag saved locally · not sent");
                }catch(JSONException e){status.setText("Could not save flag");}
            }).show();
    }
    private void checkModel(){
        if(!phoneModel.installed()){modelSetup();return;}
        job("Checking model on this phone…",()->phoneModel.selfTest(),o->{
            updateBadge();say("Local generation passed. "+phoneModel.lastStats()+"\nTry again in airplane mode to verify independent operation.");
        });
    }
    private void performanceSettings(){
        if(busy)return;
        new AlertDialog.Builder(this).setTitle("Local accelerator").setMessage(
            "Current: "+phoneModel.backend()+"\n"+phoneModel.lastStats()+"\n\nCPU is the compatibility default. GPU is experimental; unsupported initialization falls back to CPU. No vendor NPU runtime is bundled. Model weights stay on the phone.")
            .setNegativeButton("Close",null).setNeutralButton("CPU",(d,w)->switchBackend(false))
            .setPositiveButton("Try GPU",(d,w)->switchBackend(true)).show();
    }
    private void switchBackend(boolean gpu){
        job("Configuring local runtime…",()->{phoneModel.selectGpu(gpu);return phoneModel.installed()?phoneModel.selfTest():"";},o->{updateBadge();say(phoneModel.installed()?phoneModel.lastStats():"Backend selected for next model setup.");});
    }
    private void releaseModel(){
        job("Releasing model memory…",()->{phoneModel.close();return "";},o->{updateBadge();status.setText("Model memory released · files retained");});
    }
    private void updateBadge(){
        badge.setText(usePc&&pc!=null?"PAIRED PC · PRIVATE LAN":phoneModel.verified()?"ON-DEVICE AI · "+phoneModel.backend():phoneModel.installed()?"ON-DEVICE · MODEL INSTALLED":"PHONE ONLY · IMPORT MODEL");
    }
    private void modelSetup(){
        ActivityManager.MemoryInfo memory=new ActivityManager.MemoryInfo();
        ((ActivityManager)getSystemService(ACTIVITY_SERVICE)).getMemoryInfo(memory);
        String details=(phoneModel.installed()?"Model installed on your phone.":"Set up BRAD once.")+"\n\nRecommended: "+ModelDownload.NAME+" (~1.6 GB). After setup, chat runs on this phone, even in airplane mode. A compatible imported model also works.\n\n"+
            String.format(Locale.ROOT,"Device RAM: %.1f GiB · Free storage: %.1f GiB",memory.totalMem/1073741824.0,getFilesDir().getUsableSpace()/1073741824.0)+
            (memory.totalMem<5L*1024*1024*1024?"\nThis phone may need a smaller compatible model.":"");
        if(BuildConfig.LAN_ENABLED)details+="\nInterrupted downloads resume from the saved partial file.";
        new AlertDialog.Builder(this).setTitle("Your local intelligence").setMessage(details)
            .setNegativeButton("Later",null)
            .setNeutralButton("Import file",(d,w)->importModel())
            .setPositiveButton(BuildConfig.LAN_ENABLED?"Install model":"Import model",(d,w)->{
                if(!BuildConfig.LAN_ENABLED){importModel();return;}
                new AlertDialog.Builder(this).setTitle("One-time model download").setMessage("Download about 1.6 GB from Hugging Face (Apache 2.0 model). Wi-Fi recommended. Existing model is preserved until checksum verification succeeds. No chat or audio is uploaded.").setNegativeButton("Cancel",null).setPositiveButton("Download",(x,y)->downloadModel()).show();
            }).show();
    }
    private void importModel(){
        EditText hash=new EditText(this);hash.setSingleLine(true);hash.setTextSize(12);hash.setHint("Trusted SHA-256 (optional)");
        new AlertDialog.Builder(this).setTitle("Import .litertlm").setMessage("Select a compatible model file already on your phone.").setView(hash)
            .setNegativeButton("Cancel",null).setPositiveButton("Choose file",(dialog,w)->{
                expectedModelHash=hash.getText().toString().trim();
                if(!expectedModelHash.isEmpty()&&!expectedModelHash.matches("(?i)[a-f0-9]{64}")){status.setText("Invalid SHA-256");return;}
                Intent picker=new Intent(Intent.ACTION_OPEN_DOCUMENT);picker.setType("*/*");picker.addCategory(Intent.CATEGORY_OPENABLE);
                try{startActivityForResult(picker,MODEL);}catch(ActivityNotFoundException ex){status.setText("Model file picker unavailable");}
            }).show();
    }
    private void downloadModel(){
        if(busy||!BuildConfig.LAN_ENABLED)return;
        cancelInstall=false;installing=true;
        job("Preparing model installation…",()->{
            try{
                phoneModel.close();
                ModelDownload.install(this,p->runOnUiThread(()->{if(!isDestroyed()){progress.setIndeterminate(false);progress.setMax(100);progress.setProgress(p,true);status.setText("Installing local model · "+p+"%");}}),()->cancelInstall);
                if(cancelInstall)throw new IOException("Setup paused. Run Check local AI to finish.");
                runOnUiThread(()->{if(!isDestroyed()){progress.setIndeterminate(true);status.setText("Testing local model on this phone…");}});
                phoneModel.selfTest();
                return "Model downloaded, checksum verified and local inference tested. You can use BRAD without internet.";
            }finally{installing=false;}
        },o->{usePc=false;recent.clear();updateBadge();say((String)o);});
    }
    private void agentDraft(){if(!busy){String q=input.getText().toString();if(!q.startsWith("agent: "))input.setText("agent: "+q);input.setSelection(input.length());input.requestFocus();status.setText("Describe a phone task. BRAD will propose an action to review.");}}
    private void reviewAction(PhoneActions action){
        new AlertDialog.Builder(this).setTitle("Review phone action").setMessage(action.summary).setNegativeButton("Cancel",null).setPositiveButton("Open",(d,w)->launch(action.intent)).show();
    }
    private void planAction(String goal){
        if(!phoneModel.installed()){say("Install a phone model first, or use exact commands such as timer 5 minutes.");return;}
        job("Planning on this phone…",()->phoneModel.propose(goal),o->{
            if(discardChat){status.setText("Action proposal cancelled");return;}
            try{reviewAction(PhoneActions.parse((String)o));}
            catch(Exception ex){say("I cannot safely resolve that task to a supported phone action. Try timer 5 minutes, alarm 07:30, or an explicit dialer, SMS draft or calendar request.");}
        });
    }
    private void devices(){
        if(!BuildConfig.LAN_ENABLED)return;
        if(pc==null){pair();return;}
        new AlertDialog.Builder(this).setTitle("Paired PC").setMessage("PC "+pc.ip+" · private Wi-Fi. Phone AI remains independent. Choose which device answers chat; no automatic fallback.")
            .setPositiveButton("Use phone AI",(d,w)->{usePc=false;recent.clear();updateBadge();})
            .setNeutralButton("Use PC AI",(d,w)->{usePc=true;recent.clear();updateBadge();})
            .setNegativeButton("Disconnect",(d,w)->disconnect()).show();
    }
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private GradientDrawable round(int color){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(12));return d;}
    private TextView text(String value,int sp,int color){TextView t=new TextView(this);t.setText(value);t.setTextColor(color);t.setTextSize(sp);t.setPadding(0,dp(4),0,dp(4));t.setTextIsSelectable(true);return t;}
    private LinearLayout row(){LinearLayout r=new LinearLayout(this);r.setOrientation(LinearLayout.HORIZONTAL);return r;}
    private void button(LinearLayout parent,String name,Runnable action){
        Button b=new Button(this);b.setText(name);b.setTextSize(12);b.setAllCaps(false);b.setTextColor(FG);b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(PANEL));b.setOnClickListener(v->action.run());
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(dp(2),dp(3),dp(2),dp(3));parent.addView(b,p);
        b.setMinHeight(dp(48));
        if(name.equals("Send")){b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(ACCENT));b.setTextColor(BG);}
        if(!name.equals("Stop"))controls.add(b);
    }
    private TextView log(String who,String value){
        boolean user=who.equals("YOU");
        LinearLayout message=new LinearLayout(this);message.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams mp=new LinearLayout.LayoutParams(-1,-2);mp.topMargin=dp(12);mp.bottomMargin=dp(6);
        TextView label=text(who,11,MUTED);label.setTypeface(null,Typeface.BOLD);label.setGravity(user?Gravity.END:Gravity.START);message.addView(label);
        TextView bubble=text(value,16,FG);bubble.setLineSpacing(dp(3),1.08f);
        LinearLayout.LayoutParams bp=new LinearLayout.LayoutParams(user?-2:-1,-2);
        bp.gravity=user?Gravity.END:Gravity.START;
        if(user){bubble.setBackground(round(PANEL));bubble.setMaxWidth(Math.max(dp(160),getResources().getDisplayMetrics().widthPixels-dp(70)));bubble.setPadding(dp(14),dp(10),dp(14),dp(10));}
        else{bubble.setPadding(dp(4),dp(8),dp(4),dp(8));}
        message.addView(bubble,bp);chat.addView(message,mp);
        if(foreground&&android.animation.ValueAnimator.areAnimatorsEnabled()){
            message.setAlpha(0f);message.setTranslationY(dp(6));message.animate().alpha(1f).translationY(0f).setDuration(160).start();
        }
        while(chat.getChildCount()>64)chat.removeViewAt(0);
        scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
        return bubble;
    }
    private void say(String value){lastReply=value;log("BRAD",value);}
    private void setBusy(boolean value,String label){busy=value;for(Button b:controls)b.setEnabled(!value);input.setEnabled(!value);status.setText(label);if(orb!=null)orb.active(value);if(progress!=null){progress.setIndeterminate(true);progress.setVisibility(value?View.VISIBLE:View.INVISIBLE);}}
    private void job(String label,Job task,Result result){
        if(busy)return;setBusy(true,label);
        worker.execute(()->{
            try{Object value=task.run();runOnUiThread(()->{
                if(isDestroyed())return;setBusy(false,"Ready · local");
                if(!foreground){if(liveReply!=null){liveReply.append("\n[Output interrupted]");liveReply=null;}if(pendingPrompt!=null&&input.getText().length()==0)input.setText(pendingPrompt);pendingPrompt=null;return;}
                try{result.accept(value);}catch(Exception e){status.setText("Error: "+e.getMessage());}
            });}
            catch(Exception|LinkageError e){runOnUiThread(()->{if(!isDestroyed()){setBusy(false,"Operation failed");if(liveReply!=null){liveReply.append("\n[Generation incomplete]");liveReply=null;stopVoice();}updateBadge();if(pendingPrompt!=null&&input.getText().length()==0)input.setText(pendingPrompt);pendingPrompt=null;if(foreground)log("SYSTEM",String.valueOf(e.getMessage()));}});}
        });
    }
    private void pair(){
        if(!BuildConfig.LAN_ENABLED){status.setText("Offline edition has no network permission");return;}
        EditText code=new EditText(this);code.setTextSize(12);code.setHint("Paste pairing JSON from your PC");code.setMinLines(3);
        new AlertDialog.Builder(this).setTitle("Pair on private Wi-Fi").setMessage("On your PC run: bash start-mobile.sh --ip YOUR_PRIVATE_IP. Copy the code only from your own PC. Both devices must be on the same trusted network.")
            .setView(code).setNegativeButton("Cancel",null).setPositiveButton("Connect",(dialog,which)->{
                try{
                    Pairing candidate=new Pairing(code.getText().toString());
                    job("Checking pinned PC certificate…",()->candidate.request("/v1/status",null,null),o->{pc=candidate;updateBadge();say("Paired with "+pc.ip+". Phone-local AI remains the default. Choose Devices to use PC AI, or access shared files and SARA separately.");});
                }catch(Exception ex){status.setText("Invalid pairing code");}
            }).show();
    }
    private void disconnect(){pc=null;usePc=false;recent.clear();downloadPair=null;downloadName=null;downloadPath=null;updateBadge();status.setText("Disconnected. Phone-local AI and commands remain available.");}
    private void send(){
        if(busy)return;
        stopVoice();discardChat=false;
        String q=input.getText().toString().trim();if(q.isEmpty())return;
        if(q.length()>4000){status.setText("Maximum 4,000 characters");return;}
        input.setText("");log("YOU",q);
        if(q.toLowerCase(Locale.ROOT).startsWith("agent:")){String goal=q.substring(6).trim();if(goal.isEmpty()){say("Describe a phone task.");return;}planAction(goal);return;}
        try{PhoneActions exact=PhoneActions.exact(q);if(exact!=null){reviewAction(exact);return;}}catch(Exception ex){say(String.valueOf(ex.getMessage()));return;}
        if(local(q))return;
        pendingPrompt=q;
        if(usePc&&pc!=null&&BuildConfig.LAN_ENABLED){
            Pairing session=pc;
            job("Thinking on paired PC…",()->session.chat(q),o->{pendingPrompt=null;if(discardChat){status.setText("Output stopped");return;}say(((JSONObject)o).getString("reply"));});
            return;
        }
        if(!phoneModel.installed()){pendingPrompt=null;input.setText(q);say("Install or import your model once. No PC needed.");modelSetup();return;}
        String context=String.join("\n",recent);
        liveReply=log("BRAD","");spokenOffset=0;
        speakingStream=streamVoice&&prepareOfflineVoice();
        final TextView target=liveReply;
        job("Thinking on this phone…",()->phoneModel.answerStreaming(q,context,partial->runOnUiThread(()->{
            if(!isDestroyed()&&foreground&&!discardChat&&busy&&liveReply==target){
                target.setText(partial);feedVoice(partial,false);scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
            }
        })),o->{
            pendingPrompt=null;String reply=(String)o;
            if(discardChat){target.append("\n[Stopped]");liveReply=null;speakingStream=false;status.setText("Output stopped");return;}
            target.setText(reply);feedVoice(reply,true);speakingStream=false;liveReply=null;
            lastReply=reply;recent.addLast("User: "+q);recent.addLast("BRAD: "+reply);
            while(recent.size()>6)recent.removeFirst();updateBadge();status.setText(phoneModel.lastStats());
        });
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
            if(!BuildConfig.LAN_ENABLED){say("This offline edition does not open internet searches. Ask the local model instead.");return true;}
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
    private void launch(Intent intent){try{startActivity(intent);}catch(ActivityNotFoundException|SecurityException e){status.setText("No compatible app or permission for this action");}}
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
        if(request==MODEL){
            final String hash=expectedModelHash;expectedModelHash="";
            job("Importing model to private storage…",()->{phoneModel.close();String digest=ModelImport.install(this,uri,hash);runOnUiThread(()->{if(!isDestroyed())status.setText("Testing imported model locally…");});phoneModel.selfTest();return digest;},o->{usePc=false;recent.clear();updateBadge();say("Local model imported and inference tested. SHA-256: "+o);});
        }else if(request==OPEN){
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
        if(sara&&(!BuildConfig.LAN_ENABLED||pc==null)){status.setText("SARA / PC requires optional LAN pairing");return;}
        pcVoice=sara;
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC);return;}
        if(sara){recordSara();return;}
        if(!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)){status.setText("No on-device speech recognizer. Use SARA or type.");return;}
        if(recognizer!=null)recognizer.destroy();
        recognizer=SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        final SpeechRecognizer active=recognizer;
        active.setRecognitionListener(new RecognitionListener(){
            public void onReadyForSpeech(Bundle p){if(recognizer==active)status.setText("Listening on this phone…");}
            public void onBeginningOfSpeech(){}public void onRmsChanged(float v){}public void onBufferReceived(byte[] b){}public void onEndOfSpeech(){}public void onPartialResults(Bundle b){}public void onEvent(int type,Bundle b){}
            public void onError(int error){if(recognizer!=active)return;recognizer=null;active.destroy();setBusy(false,"Local speech unavailable ("+error+"). Install a device language pack or use SARA.");}
            public void onResults(Bundle b){if(recognizer!=active)return;recognizer=null;active.destroy();setBusy(false,"Review transcript, then Send");ArrayList<String> list=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);if(list!=null&&!list.isEmpty())input.setText(list.get(0));}
        });
        Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);i.putExtra(RecognizerIntent.EXTRA_LANGUAGE,"en-IN");i.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
        setBusy(true,"Preparing local voice…");
        try{active.startListening(i);}catch(Exception e){recognizer=null;active.destroy();setBusy(false,"Local voice unavailable");}
    }
    @Override public void onRequestPermissionsResult(int r,String[] p,int[] grants){
        super.onRequestPermissionsResult(r,p,grants);
        if(r==MIC&&grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED&&foreground)voice(pcVoice);
    }
    private void recordSara(){
        Pairing session=pc;if(session==null)return;
        new AlertDialog.Builder(this).setTitle("SARA Hinglish").setMessage("Record up to 6 seconds. Audio is sent only to your paired PC over encrypted local Wi-Fi for transcription. Review the transcript before sending any command.").setNegativeButton("Cancel",null).setPositiveButton("Record",(d,w)->{
            cancelVoice=false;recording=true;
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
                if(cancelVoice||!foreground||out.size()<11200)throw new IOException("Recording cancelled or too short");
                byte[] audio=out.toByteArray();return session.request("/v1/voice",audio,"application/octet-stream").getString("transcript");
            },o->{if(!cancelVoice){input.setText((String)o);status.setText("SARA transcript ready · review then Send");}else status.setText("Voice result discarded");});
        }).show();
    }
    private void stopVoice(){speakingStream=false;cancelVoice=true;recording=false;if(recognizer!=null){SpeechRecognizer active=recognizer;recognizer=null;active.cancel();active.destroy();setBusy(false,"Voice stopped");}if(tts!=null)tts.stop();}
    private boolean prepareOfflineVoice(){
        if(!ttsReady||tts==null)return false;
        android.speech.tts.Voice selected=null;
        if(tts.getVoices()!=null)for(android.speech.tts.Voice v:tts.getVoices())if(!v.isNetworkConnectionRequired()&&v.getLocale().getLanguage().equals("en")){if(selected==null||v.getLocale().getCountry().equals("IN"))selected=v;}
        return selected!=null&&tts.setVoice(selected)==TextToSpeech.SUCCESS;
    }
    private void feedVoice(String full,boolean done){
        if(!speakingStream||!foreground||discardChat||tts==null)return;
        while(spokenOffset<full.length()){
            String rest=full.substring(spokenOffset);
            Matcher boundary=Pattern.compile("[.!?।]\\s+|\\n").matcher(rest);
            int end=boundary.find()?boundary.end():0;
            if(end==0&&rest.length()>=180){end=rest.lastIndexOf(' ',180);if(end<40)end=180;}
            if(end==0&&done)end=rest.length();
            if(end==0)break;
            String part=rest.substring(0,end).trim();spokenOffset+=end;
            if(!part.isEmpty())tts.speak(part,TextToSpeech.QUEUE_ADD,null,"brad-"+spokenOffset);
        }
    }
    private void speak(){
        if(lastReply.isEmpty()||!prepareOfflineVoice()){status.setText("Install a supported offline voice or generate a reply first");return;}
        tts.speak(lastReply.substring(0,Math.min(3000,lastReply.length())),TextToSpeech.QUEUE_FLUSH,null,"brad");
    }
    @Override protected void onStart(){super.onStart();foreground=true;idleHandler.removeCallbacks(idleRelease);if(badge!=null)updateBadge();}
    @Override protected void onStop(){foreground=false;discardChat=true;stopVoice();idleHandler.removeCallbacks(idleRelease);idleHandler.postDelayed(idleRelease,90000L);super.onStop();}
    @Override protected void onDestroy(){idleHandler.removeCallbacks(idleRelease);discardChat=true;cancelInstall=true;cancelVoice=true;recording=false;if(recognizer!=null){SpeechRecognizer active=recognizer;recognizer=null;active.destroy();}if(tts!=null)tts.shutdown();worker.execute(()->{try{phoneModel.close();}catch(Exception ignored){}});worker.shutdown();super.onDestroy();}
}
