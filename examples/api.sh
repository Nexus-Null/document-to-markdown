#!/bin/sh
# Run the hosted Actor on Apify and get the Markdown back in one call.
# Needs an Apify API token: https://console.apify.com/settings/integrations
curl -s -X POST \
  "https://api.apify.com/v2/acts/Nexus.Null~document-to-markdown/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"documentUrls": ["https://arxiv.org/pdf/2408.09869"]}' \
  | python3 -c 'import json,sys; [print(d["markdown"]) for d in json.load(sys.stdin)]'
