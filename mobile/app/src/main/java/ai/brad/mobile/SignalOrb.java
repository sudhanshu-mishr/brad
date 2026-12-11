package ai.brad.mobile;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.*;
import android.view.View;

final class SignalOrb extends View {
    private final Paint p=new Paint(3);
    private float phase=0;
    private boolean active;
    private ValueAnimator animator;
    SignalOrb(Context context){super(context);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);}
    void active(boolean value){
        if(active==value)return;
        active=value;
        stopAnimation();
        if(value&&isAttachedToWindow()&&ValueAnimator.areAnimatorsEnabled()){
            animator=ValueAnimator.ofFloat(0f,1f);
            animator.setDuration(1500);animator.setRepeatCount(ValueAnimator.INFINITE);animator.setRepeatMode(ValueAnimator.REVERSE);
            animator.addUpdateListener(a->{phase=(float)a.getAnimatedValue();invalidate();});animator.start();
        }else invalidate();
    }
    private void stopAnimation(){if(animator!=null){animator.cancel();animator=null;}phase=0;}
    @Override protected void onDetachedFromWindow(){stopAnimation();super.onDetachedFromWindow();}
    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        float x=getWidth()/2f,y=getHeight()/2f,r=Math.min(x,y)*.84f;
        p.setStyle(Paint.Style.FILL);p.setColor(0xff102b2b);c.drawCircle(x,y,r*.64f,p);
        p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(Math.max(1,r*.015f));p.setColor(0xff27494c);
        c.drawCircle(x,y,r,p);c.drawCircle(x,y,r*.81f,p);
        p.setColor(active?0xff86ebd2:0xff4c9f96);p.setStrokeWidth(Math.max(1.5f,r*.025f));
        c.drawArc(x-r*.9f,y-r*.9f,x+r*.9f,y+r*.9f,active?phase*100-90:-90,100+phase*100,false,p);
        c.drawCircle(x,y,r*.64f,p);
        Path wave=new Path();wave.moveTo(x-r*.47f,y);
        float[] h={0,-.20f,.30f,-.41f,.25f,-.14f,0};
        for(int i=0;i<h.length;i++)wave.lineTo(x-r*.47f+i*r*.94f/(h.length-1),y+h[i]*r*(.78f+phase*.22f));
        p.setStrokeCap(Paint.Cap.ROUND);p.setStrokeJoin(Paint.Join.ROUND);p.setStrokeWidth(Math.max(2,r*.045f));c.drawPath(wave,p);
    }
}
