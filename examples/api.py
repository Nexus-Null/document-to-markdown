"""Hosted version: pip install apify-client, set APIFY_TOKEN."""
import os

from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("Nexus.Null/document-to-markdown").call(run_input={
    "documentUrls": ["https://arxiv.org/pdf/2408.09869"],
    "extractTables": True,
})
for item in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(item["fileName"], item["status"], item["pages"], "pages")
    print(item["markdown"][:500])
