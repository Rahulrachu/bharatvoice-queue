"""Wait-time estimator: transparent, no fake precision.
ETA = patients ahead x consult minutes / doctors, critical = 0.
Range widens with queue length; method stated in API/UI."""
CONSULT_MIN={"critical":8,"high":7,"normal":6,"low":4}
def estimate(position,urgency,ahead_urgencies=(),doctors=1,observed_consult_min=None):
    doctors=max(1,int(doctors or 1))
    if urgency=="critical" or position==1:
        eta=0 if urgency=="critical" else 2
    else:
        ahead=list(ahead_urgencies)[:max(0,position-1)]
        base=observed_consult_min or 6
        mins=sum(CONSULT_MIN.get(u,base) for u in ahead) if ahead else (position-1)*base
        eta=round(mins/doctors)
    spread=max(2,round(eta*0.35)) if eta else 0
    return {"eta_min":eta,"eta_low_min":max(0,eta-spread),"eta_high_min":eta+spread,
            "doctors":doctors,"method":"patients ahead x consult minutes by urgency / doctors; critical=0; range ±35%"}
