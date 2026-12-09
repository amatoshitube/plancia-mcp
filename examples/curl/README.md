# Plancia API with curl

Set your key first (create it in the Plancia account area > API):

```bash
export PLANCIA_API_KEY=pl_your_key_here
```

- `prices.sh`: price list, no key needed
- `clip.sh "description"`: create a 10-second AI clip and download it
- `translate.sh VIDEO_URL LANGUAGE [MODE]`: translate a video (MODE: traduci, labiale or bocca)

Requires `curl` and `jq`.
