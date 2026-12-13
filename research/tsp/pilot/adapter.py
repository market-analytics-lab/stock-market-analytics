"""Causal two-fund planner with mandatory independent Phase 3 journal replay."""
from collections import defaultdict
from dataclasses import asdict
from decimal import Decimal as D, localcontext
from tsp_research.policy import State, decide, mix, outcome, C, G, ARMS
from tsp_research.execution import Order, posting, MODERN
from tsp_research.ledger import simulate, fingerprint


def replay(*args,**kwargs):
    with localcontext() as ctx:
        ctx.prec=36
        return _run(*args,**kwargs)


def _run(arm, signals, nav, sessions, initial, pays=(), *, lag=0, deposits_first=False,
         reopen=MODERN, restricted=False, opening_count=0, miss=None, aged=False):
    if arm=='BR3': arm='P2'
    elif arm.startswith('P2'): raise ValueError('held')
    if arm not in ARMS or lag not in (0,1,2,3) or sessions!=sorted(set(sessions)):
        raise ValueError('Invalid configuration')
    first,last=sessions[0],sessions[-1]
    if list(signals)!=sorted(signals) or any(k!=v.day for k,v in signals.items()):
        raise ValueError('Unordered frames')
    state=State()
    route=100 if arm=='C-flow' else 80
    counts=defaultdict(int,{first[:7]:opening_count})
    orders,trace,issues=[],[],[]
    reasons={}
    deposits=defaultdict(list)
    for pay in pays:
        deposits[pay['post']].append(pay)
    pending,queue={},{}
    days=set(sessions)
    account={}
    visible=D(80)
    eps=D('1e-20')
    for day in sorted(days | {s for s in signals if first<s<=last}):
        actions=[]
        turned=D(0)
        pct=D(0)
        if day in days:
            # Consume yesterday's intent before seeing today's prices.
            if not '2022-05-26'<=day<reopen:
                for kind,(known,p,reason,ep) in queue.items():
                    if day<=known:
                        raise ArithmeticError('Same close')
                    o=Order(day+'T10:00',kind,mix(p),known=known+'T20:00')
                    post,status=posting(o,sessions,lag,reopen)
                    if day==miss or (miss=='first' and not orders and not any(a[0]=='missed' for t in trace for a in t['actions'])) or (restricted and kind=='allocate' and '2008-04-01'<=day<'2008-05-01'):
                        if miss!='first' and day!=miss:
                            orders.append(o)
                        actions.append(('missed' if miss=='first' or day==miss else 'mail-only',kind,p))
                        if kind=='allocate':
                            outcome(state,reason,p,False,ep)
                        continue
                    orders.append(o)
                    reasons[o.at,kind]=reason
                    # Hide the end of a truncated tape from the controller.
                    actions.append(('submitted',kind,p))
                    if status.startswith('blackout'):
                        issues.append((day,status))
                        if kind=='allocate':
                            outcome(state,reason,p,False,ep)
                    else:
                        pending[kind]=(post,p,reason,ep,day)
                queue.clear()
            prices=nav[day]
            if any(not prices[k].is_finite() or prices[k]<=0 for k in (C,G)):
                raise ValueError('Invalid NAV')
            if day==first:
                account['opening']=[D(initial)*4/5,D(initial)/5]
            else:
                for b in account.values():
                    b[0]*=prices[C]/prev[C]
                    b[1]*=prices[G]/prev[G]
            prev=prices
            def total():
                return sum(x+y for x,y in account.values())
            def equity():
                return sum(b[0] for b in account.values())
            def deposit():
                for pay in deposits[day]:
                    for k in ('employee','automatic','match'):
                        if pay[k]:
                            b=account.setdefault(k,[D(0),D(0)])
                            b[0]+=pay[k]*route/100
                            b[1]+=pay[k]*(100-route)/100
            if 'elect' in pending and pending['elect'][0]==day:
                route=pending.pop('elect')[1]
                actions.append(('effective','elect',route))
            if deposits_first:
                deposit()
            if 'allocate' in pending and pending['allocate'][0]==day:
                _,p,reason,ep,submitted=pending.pop('allocate')
                bucket=day[:7]
                changes={k:(x+y)*p/100-x for k,(x,y) in account.items()}
                if day>='2008-05-01' and counts[bucket]>=2 and any(v>=0 for v in changes.values()):
                    status='restricted'
                elif max(map(abs,changes.values()))<eps:
                    status='no-op'
                else:
                    status='posted'
                    delta=sum(changes.values())
                    if reason=='deploy' and delta < -eps:
                        actions.append(('signed-sale','allocate',p))
                    turned=abs(delta)
                    pct=turned/total()
                    for k,v in changes.items():
                        account[k][0]+=v
                        account[k][1]-=v
                    counts[bucket]+=1
                outcome(state,reason,p,status!='restricted',ep)
                if reason in ('weekly','monthly') and state.regime!=p:
                    state.retry=state.regime
                actions.append((status,'allocate',p))
            if not deposits_first:
                deposit()
            visible=100*equity()/total()
            if abs(visible-100)<eps:
                visible=D(100)
        if day in signals and day>first:
            # Pending orders are immutable. An unsubmitted intent can be superseded.
            f=signals[day]
            clock=(f.weekly if arm.startswith('P1') else
                   True if arm.startswith('P2') else f.monthly)
            if clock and queue:
                for kind,(_,p,why,ep) in queue.items():
                    if kind=='allocate':
                        outcome(state,why,p,False,ep)
                    actions.append(('expired',kind,p))
                queue.clear()
            # A recovery before a delayed buy posts still owes a reset, even
            # if current assets happen to be exactly 80/20 before that fill.
            active=state.episode
            a,e,why=decide(arm,state,f,trace[-1]['weight'] if aged and trace else visible,route)
            if 'allocate' in pending:
                if active and not state.episode:
                    state.reset_due=True
                if arm.startswith('P1') and f.weekly and state.regime!=pending['allocate'][1]:
                    state.retry=state.regime
            if why in ('abstain','satisfied'):
                actions.append((why,arm,None))
            for kind,p in [('allocate',a),('elect',e)]:
                if p is None:
                    continue
                if kind in pending:
                    old=pending[kind][1]
                    actions.append(('coalesced' if old==p else 'pending-conflict',kind,p))
                    if old!=p and kind=='allocate':
                        outcome(state,why,p,False,state.episode)
                    continue
                queue[kind]=(day,p,why,state.episode)
                actions.append((why,kind,p))
        trace.append(dict(day=day,weight=visible,route=route,balance=total(),turn=turned,
                          turnover=pct,actions=actions,state=asdict(state),queue=queue.copy(),
                          pending={k:v[1:] for k,v in pending.items()}))
    result=simulate(nav,sessions,initial,mix(80),pays,orders,
                    election=mix(100 if arm=='C-flow' else 80),lag=lag,
                    deposits_first=deposits_first,reopen=reopen,restricted=restricted,
                    opening_count=opening_count)
    # Independent dollar compounding vs Phase 3 per-source shares at every NAV.
    shadow={r['day']:r for r in trace}
    for r in result['daily']:
        if 'balance' not in r:
            continue
        x=shadow[r['day']]
        amount=sum(b.get(C,0) for b in r['shares'].values())*nav[r['day']][C]
        if (abs(x['balance']-r['balance'])>eps or mix(x['route'])!=r['route'] or
                abs(100*amount/r['balance']-x['weight'])>eps):
            raise ArithmeticError('Shadow ledger disagreement '+r['day'])
    if [(e['day'],e['status']) for e in result['events']]!=[
        (x['day'],a) for x in trace for a,_,_ in x['actions'] if a in ('posted','restricted','no-op')]:
        raise ArithmeticError('Execution disagreement')
    result.update(reasons=reasons,trace=trace,orders=orders,issues=issues,state_hash=fingerprint(trace))
    return result
