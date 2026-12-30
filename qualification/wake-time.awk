# Linux 6.18.70, ftrace clock=boot. The clock catches up in syscore_resume.
# Approximate interval only. Never infer manual vs spontaneous from duration.
function timestamp(    i) {
    for (i=1; i<=NF; i++) if ($i == "suspend_resume:") return $(i-1)+0
    return -1
}
/entries-in-buffer\/entries-written:/ {
    split($3, counts, "/")
    complete=(counts[1]+0 > 0 && counts[1] == counts[2])
}
/suspend_resume: machine_suspend\[3\] begin/ { machines++ }
/suspend_resume: syscore_resume\[0\] begin/ { starts++; start=timestamp() }
/suspend_resume: syscore_resume\[0\] end/ { ends++; stop=timestamp() }
END {
    if (!complete || machines!=1 || starts!=1 || ends!=1 || start<=0 || stop<=start) {
        print "Incomplete or ambiguous S3 trace"
        exit 1
    }
    printf "Estimated sleep interval (boot clock): %.2f s\n", stop-start
}
