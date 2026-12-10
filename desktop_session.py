"""UI-independent conversation context and one-shot approval queue."""
from collections import deque
from local_runtime import check_action

class DesktopSession:
    def __init__(self):
        self.allow_web = False
        self.history = deque(maxlen=8)
        self.pending = deque()

    def context(self):
        return [dict(turn) for turn in self.history]

    def accept(self, prompt, plan):
        if self.pending:
            raise RuntimeError("Resolve the previous action queue first")
        self.history.extend([{"role":"user","text":prompt[:4000]},
                             {"role":"assistant","text":plan["reply"][:4000]}])
        rejected=[]
        for action in plan["actions"]:
            try:
                self.pending.append(check_action(action,self.allow_web))
            except (ValueError,PermissionError) as exc:
                rejected.append(str(exc))
        return rejected

    def next_action(self):
        return dict(self.pending[0]) if self.pending else None

    def approve(self, displayed):
        if not self.pending or self.pending[0]!=displayed:
            raise ValueError("Approval no longer matches the queued action")
        approved=self.pending.popleft()
        return check_action(approved,self.allow_web)

    def discard(self):
        self.pending.clear()

    def set_web(self, enabled):
        self.discard()
        self.allow_web=bool(enabled)

    def clear(self):
        self.discard()
        self.history.clear()
