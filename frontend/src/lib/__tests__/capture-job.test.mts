import assert from "node:assert/strict"
import { test } from "node:test"
import { projectCapture, emptyProjection, activeCapture, normalizeCaptureUrl } from "../captureJob.ts"
import type { CaptureStatusResponse } from "../bridge.ts"

const status = (id:string, revision:number, sequences:number[], worker_alive=true):CaptureStatusResponse => ({
  success:true, worker_alive, logs:sequences.map(sequence => ({kind:"info",sequence})),
  job:{id,revision,mode:"batch",state:"running",urls:["https://example.com"],index:0,current_url:"https://example.com",results:[],started_at:1,progress:{},options:{}}
})
test("server job survives unavailable status, deduplicates deltas, ignores stale revisions", () => {
  const current = projectCapture(emptyProjection,status("a",3,[1,2,3]))
  const disconnected = projectCapture(current,{success:false,worker_alive:false,job:null,logs:[],error:"offline"})
  assert.equal(disconnected.job?.id,"a")
  assert.equal(activeCapture(disconnected.job,disconnected.workerAlive),true)
  assert.equal(disconnected.connected,false)
  const reconnected = projectCapture(disconnected,status("a",5,[3,4,5]))
  assert.deepEqual(reconnected.logs.map(x=>x.sequence),[1,2,3,4,5])
  assert.equal(projectCapture(reconnected,status("a",2,[1])).job?.revision,5)
  const next=projectCapture(reconnected,status("b",1,[1]))
  assert.deepEqual(next.logs.map(x=>x.sequence),[1])
})
test("URL validation distinguishes explicit HTTP, hostname ports and credentials", () => {
  assert.equal(normalizeCaptureUrl("docs.example.com/guide").url,"https://docs.example.com/guide")
  assert.equal(normalizeCaptureUrl("docs.example.com:8443").url,"https://docs.example.com:8443/")
  assert.equal(normalizeCaptureUrl("http://127.0.0.1:8080/").url,"http://127.0.0.1:8080/")
  for (const value of ["file:///tmp/a","https://user:pass@example.com","javascript:alert(1)","not a url"]) assert.ok(normalizeCaptureUrl(value).error)
})
