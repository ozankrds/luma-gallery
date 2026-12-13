# Demo recording checklist

Target 9 minutes, maximum 10. Complete cloud deployment and record real behavior before checking these off.

| Time | Show |
|---|---|
| 0:00–0:50 | Purpose: private gallery. README architecture diagram; AWS Lambda HTTPS frontend with private S3 and Google Cloud API/data/event processing. Entra ID supplies the required Microsoft sign-in. |
| 0:50–1:40 | Deployed URL, Microsoft sign-in, private gallery. No local-development banner. |
| 1:40–3:10 | Upload an image; pending/ready status and thumbnail. Show Firestore record and function invocation from the Storage event. |
| 3:10–4:20 | Rename, reload to demonstrate persistence, open original. Show unsigned bucket access denied. |
| 4:20–5:00 | Allow analytics and upload a second image; show `upload_photo` in GA4 real-time or DebugView. |
| 5:00–6:20 | Terraform stacks, remote state, budget resources, private bucket and runtime IAM definitions. |
| 6:20–7:30 | Actual PR plan and main deployment runs; OIDC permissions and trust. |
| 7:30–8:05 | Secret Manager secret name and worker reference, without revealing its payload. |
| 8:05–9:00 | Actual AWS and Google Cloud costs, budget alerts, contribution table, limitations and intended cleanup. |

Prepare the tabs, pipeline links and a non-sensitive test image before recording. GA4 can take time to display events, so test it in advance. Do not show tokens, secret payloads, Terraform state content or private account information.

Verified evidence is already in the repository: [GA4 events](evidence/ga4-realtime.jpg), [AWS costs](evidence/aws-costs.jpg) and [Google Cloud costs](evidence/gcp-costs.jpg). Both generated demo photos are ready in the live gallery. Use [PR #3's successful plan](https://github.com/ozankrds/luma-gallery/actions/runs/49113076115) and [its successful merge deployment](https://github.com/ozankrds/luma-gallery/actions/runs/49115551590) for the pipeline demonstration. Refresh billing before recording: the AWS screenshot reports USD 0.00 but has no detailed usage data yet; Google reports TRY 0.00 net after savings. These are reported totals, not a promise of zero future cost.

After recording, add the instructor-accessible video URL and real cost screenshots to the README. Destroy the application infrastructure after the recording, then handle retained artifacts and state deliberately.
