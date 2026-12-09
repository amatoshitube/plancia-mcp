#!/usr/bin/env bash
# Plancia price list in EUR. No API key needed.
curl -s https://plancia.io/v1/prezzi | jq .
