# KG client contract fixtures

These files are trimmed projections of real `POST /api/rag/chat` responses from
the Python KG service, one per status family. They intentionally include extra
Python fields (diagnostics, raw URLs, candidate evidence, withheld values) so
the contract tests prove those fields are stripped and never forwarded.

## Refreshing fixtures

1. Start the KG service (Compose or `python app.py` in
   `knowledge-agent/house-a-domain`).
2. Send a representative request to capture the raw response, for example:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://localhost:8765/api/rag/chat `
     -ContentType 'application/json' `
     -Body (@{
       question = '接待廳的冰箱尺寸是多少？'
       houseId = 'HOUSE-A'
       sceneId = 'A-SC01'
       objectId = $null
       conversationId = $null
       mode = 'showroom'
       useLlm = $true
     } | ConvertTo-Json)
   ```

3. Keep only the stable contract fields needed by
   `lib/kg/schemas.ts` (`status`, `message`, `conversationId`, `houseId`,
   `sceneId`, `publicationMode`, `candidates`, `citations`, `routes`,
   `withheldFields`, `retryable`). Remove any secret or oversized payload.
   Keep a couple of extra fields only when they are useful to verify stripping.
4. Run `npm run test:kg` to confirm every fixture parses and normalizes.
