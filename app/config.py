import secrets


raplid = secrets.token_hex(20)
settings = {
    "role": "master",
    'offset':0,
    'replid' :raplid,
    'replicas':set(),
    'global':{}, 
    'last_write': 0, 
}