import secrets


raplid = secrets.token_hex(20)
print(raplid)
settings = {
    "role": "master",
    'offset':0,
    'replid' :raplid
}