// SPDX-License-Identifier: MIT
// A single voluntary PAM check for the calling user. Never grant privileges.
#include <locale.h>
#include <pwd.h>
#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int info(int n, const struct pam_message **m,
                struct pam_response **out, void *unused)
{
    (void)unused;
    if (n < 1 || n > PAM_MAX_NUM_MSG) return PAM_CONV_ERR;
    for (int i = 0; i < n; ++i) {
        if (m[i]->msg_style != PAM_TEXT_INFO && m[i]->msg_style != PAM_ERROR_MSG)
            return PAM_CONV_ERR;
        puts(m[i]->msg);
    }
    fflush(stdout);
    *out = calloc(n, sizeof **out);
    return *out ? PAM_SUCCESS : PAM_BUF_ERR;
}

int main(void)
{
    setlocale(LC_ALL, "");
    if (!getuid() || getuid() != geteuid()) return 2;
    struct passwd *caller = getpwuid(getuid());
    if (!caller) return 2;
    const struct pam_conv conv = { info, NULL };
    pam_handle_t *p = NULL;
    int rc = pam_start_confdir("t1-reader", caller->pw_name, &conv, CONF, &p);
    if (rc != PAM_SUCCESS) return 2;
    rc = pam_authenticate(p, 0);
    printf("pam_fprintd: %s (%d)\n", pam_strerror(p, rc), rc);
    if (pam_end(p, rc) != PAM_SUCCESS) return 2;
    return rc == PAM_SUCCESS ? 0 : 1;
}
