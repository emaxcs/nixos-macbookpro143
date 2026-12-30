// SPDX-License-Identifier: MIT
// Only run inside the disposable namespace created by pam-password.sh.
#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pwd.h>
#include <shadow.h>

struct trial { const char *answer; int prompts; };

static int respond(int n, const struct pam_message **m,
                   struct pam_response **out, void *data)
{
    struct trial *t = data;
    if (n != 1 || m[0]->msg_style != PAM_PROMPT_ECHO_OFF || t->prompts++)
        return PAM_CONV_ERR;
    *out = calloc(1, sizeof **out);
    if (!*out) return PAM_BUF_ERR;
    (*out)->resp = strdup(t->answer);
    if (!(*out)->resp) {
        free(*out);
        *out = NULL;
        return PAM_BUF_ERR;
    }
    return PAM_SUCCESS;
}

int main(void)
{
    if (access("/etc/t1-disposable", F_OK)) return 1;
    if (getuid() != 0 || !getpwnam("t1fixture") || !getspnam("t1fixture")) return 4;
    const char *answers[] = { "incorrect", "fixture-only", "" };
    for (int i = 0; i < 3; i++) {
        struct trial t = { answers[i], 0 };
        struct pam_conv conv = { respond, &t };
        pam_handle_t *p = NULL;
        if (pam_start("t1-test", "t1fixture", &conv, &p) != PAM_SUCCESS)
            return 2;
        int rc = pam_authenticate(p, 0);
        printf("case %d: prompts=%d PAM=%d\n", i, t.prompts, rc);
        if (pam_end(p, rc) != PAM_SUCCESS || t.prompts != 1 ||
            rc != (i == 1 ? PAM_SUCCESS : PAM_AUTH_ERR))
            return 3;
    }
    return 0;
}
