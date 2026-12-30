import re,json,jsonschema
t=open(r"I:\Claude Projects\_SDKs\Recomp tools\RECOMPLAUNCHER-AGENT.md",encoding="utf-8").read()
s=t[t.index("# The JSON schema"):]; s=json.loads(re.search(r"`{3,}json\n(.*?)\n`{3,}",s,re.S).group(1))
d=json.load(open(r"I:\Recomps\MotorStorm\release\recomplauncher.json",encoding="utf-8"))
e=list(jsonschema.validators.validator_for(s)(s).iter_errors(d)); print("schema errors:",len(e))
for x in e[:9]: print(list(x.path),x.message[:300])
