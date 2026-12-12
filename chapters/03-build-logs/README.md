# 03 · Why the build couldn’t publish the archive

The publish job couldn’t find its archive. The first error in the log
was a timeout, but the cache had recovered by the time publish ran.
I wanted to know which of the other errors had held up the build.

Run from the project root with Python 3.11+. The input is a fictional log
embedded in [the script](../../harness_lab/build_logs.py). No build runs.

```sh
python -m harness_lab.build_logs
python -m harness_lab.build_logs --truncated
```

## From the missing archive to the schema <a id="read-the-evidence-backwards"></a>

Each line gives a job, its terminal status, its prerequisites and a message.
A dash means the job has no prerequisites. Later events for the same job
replace earlier attempts in this one build.

I started with the last line. Publish needed the cache and the
package. The cache had recovered on retry, so I followed the package
back to its two inputs. The assets were ready. The job that generates
the client from the schema had failed.

That gives me `publish -> package -> schema`. On line 3 the message is
`duplicate field order_id`. I’d check the schema for that declaration.
The log doesn’t say who introduced it. The screenshot failed too, but
none of the jobs on that path needed it.

The second command removes the schema entry. I can still see that
the package job is missing its client. To find out why, I’d need the
output from the schema job. The script reports `UNKNOWN`.

There’s another case to try with the full log. Changing `assets OK`
to `assets ERROR` in a copy of the script gives the package job two
failed inputs. The trace should include both paths.

## Logs from several builds <a id="adapt-it-to-your-own-build"></a>

I’d use a sanitised log from a build I’d already diagnosed, keeping the
build ID, attempt, dependencies and original line numbers. Here all the
retries finish before any dependent job runs, so I can take the last
entry for each job. With interleaved builds I’d have to separate them
and find out which attempt each job used.

The cases I’d want to test include successful retries, several failures
at once, missing lines and circular dependencies. I can use code to
follow the links and flag gaps. I’d still want to check whether the
failure it found accounted for the symptom.

## What if the retry came too late?

Run a second, offline exercise from the repository root.

~~~sh
python -m harness_lab.triage
~~~

In build 42 the schema job succeeded on its second attempt, on line 7.
By then the package job had already run. Line 6 records that it used
`schema@1`. The failed attempt is on line 4. I’d have missed it if I’d
used the last entry for each job as I did in the first example.

The command shows the difference between listing the errors in build 42
and tracing the inputs to publish. It then repeats the check without
line 4. The [exercise](../../harness_lab/triage/exercise.py) grades the
line number and cause together. Without that line the script refers
the build for review.

The [local rules](../../harness_lab/triage/views.py) can also refer a
case for review if the wording is unfamiliar. One way to try this is to
rephrase the duplicate-field message in a copy of the log.

In the [48-build study](../../docs/BUILD_LOGS.md) I compared the same
model with each view of the log and tried the fixed rules on their own.

[Local checks](../../tests/test_build_logs.py) · [Project guide](../../README.md)
