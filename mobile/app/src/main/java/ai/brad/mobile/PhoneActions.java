package ai.brad.mobile;

import android.content.Intent;
import android.net.Uri;
import android.provider.AlarmClock;
import android.provider.Settings;
import android.provider.CalendarContract;
import org.json.JSONObject;
import java.util.regex.*;

final class PhoneActions {
    static final String SCHEMA="Return only one JSON object. Allowed forms: {\"kind\":\"timer\",\"seconds\":60}; {\"kind\":\"alarm\",\"hour\":7,\"minute\":30}; {\"kind\":\"dial\",\"number\":\"1234567890\"}; {\"kind\":\"sms\",\"number\":\"1234567890\",\"text\":\"hello\"}; {\"kind\":\"settings\"}; {\"kind\":\"calendar\",\"title\":\"Study\"}; or {\"kind\":\"unsupported\"}. Never send, call, buy, delete, access credentials, or execute arbitrary commands. Only plan explicit user requests. Never invent a phone number or time.";
    final Intent intent;
    final String summary;
    private PhoneActions(Intent i,String s){intent=i;summary=s;}
    static PhoneActions parse(String raw)throws Exception{
        JSONObject obj=new JSONObject(raw.trim());
        String kind=obj.getString("kind");
        java.util.Set<String> allowed;
        switch(kind){
            case "timer":allowed=java.util.Set.of("kind","seconds");break;
            case "alarm":allowed=java.util.Set.of("kind","hour","minute");break;
            case "dial":allowed=java.util.Set.of("kind","number");break;
            case "sms":allowed=java.util.Set.of("kind","number","text");break;
            case "calendar":allowed=java.util.Set.of("kind","title");break;
            case "settings":allowed=java.util.Set.of("kind");break;
            default:throw new IllegalArgumentException("Unsupported task");
        }
        // Android's org.json.JSONObject exposes length()/has(), not keySet().
        // Require every expected key and reject extra keys without weakening validation.
        if(obj.length()!=allowed.size())throw new IllegalArgumentException("Invalid action arguments");
        for(String key:allowed){
            if(!obj.has(key))throw new IllegalArgumentException("Missing action argument: "+key);
        }
        switch(kind){
            case "timer":{
                int sec=obj.getInt("seconds");if(sec<1||sec>86400)throw new IllegalArgumentException("Timer must be 1–86400 seconds");
                return new PhoneActions(new Intent(AlarmClock.ACTION_SET_TIMER).putExtra(AlarmClock.EXTRA_LENGTH,sec).putExtra(AlarmClock.EXTRA_SKIP_UI,false),"Open timer for "+sec+" seconds");
            }
            case "alarm":{
                int h=obj.getInt("hour"),m=obj.getInt("minute");if(h<0||h>23||m<0||m>59)throw new IllegalArgumentException("Invalid alarm time");
                return new PhoneActions(new Intent(AlarmClock.ACTION_SET_ALARM).putExtra(AlarmClock.EXTRA_HOUR,h).putExtra(AlarmClock.EXTRA_MINUTES,m).putExtra(AlarmClock.EXTRA_SKIP_UI,false),String.format(java.util.Locale.ROOT,"Open alarm for %02d:%02d",h,m));
            }
            case "dial":case "sms":{
                String number=obj.getString("number");if(!number.matches("\\+?[0-9]{3,15}"))throw new IllegalArgumentException("Enter an explicit telephone number");
                if(kind.equals("dial"))return new PhoneActions(new Intent(Intent.ACTION_DIAL,Uri.fromParts("tel",number,null)),"Open dialer for "+number+" (you make the call)");
                String text=obj.getString("text");if(text.isBlank()||text.length()>1600)throw new IllegalArgumentException("Invalid message");
                return new PhoneActions(new Intent(Intent.ACTION_SENDTO,Uri.fromParts("smsto",number,null)).putExtra("sms_body",text),"Draft SMS to "+number+":\n"+text+"\nYou send it manually.");
            }
            case "calendar":{
                String title=obj.getString("title");if(title.isBlank()||title.length()>200)throw new IllegalArgumentException("Invalid event");
                return new PhoneActions(new Intent(Intent.ACTION_INSERT,CalendarContract.Events.CONTENT_URI).putExtra(CalendarContract.Events.TITLE,title),"Open calendar draft: "+title);
            }
            default:return new PhoneActions(new Intent(Settings.ACTION_SETTINGS),"Open Android settings");
        }
    }
    static PhoneActions exact(String input)throws Exception{
        Matcher t=Pattern.compile("^(?:set )?timer (?:for )?(\\d{1,5}) (seconds?|minutes?|mins?)$",Pattern.CASE_INSENSITIVE).matcher(input.trim());
        if(t.matches()){
            int n=Integer.parseInt(t.group(1));if(t.group(2).toLowerCase(java.util.Locale.ROOT).startsWith("m"))n*=60;
            return parse(new JSONObject().put("kind","timer").put("seconds",n).toString());
        }
        Matcher a=Pattern.compile("^(?:set )?alarm (?:for )?(\\d{1,2}):(\\d{2})$",Pattern.CASE_INSENSITIVE).matcher(input.trim());
        if(a.matches())return parse(new JSONObject().put("kind","alarm").put("hour",Integer.parseInt(a.group(1))).put("minute",Integer.parseInt(a.group(2))).toString());
        return null;
    }
}
