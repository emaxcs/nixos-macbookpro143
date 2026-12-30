// SPDX-License-Identifier: MIT
// Private PAM configuration only. No password, device or live system bus.
#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>

static int reject(int n, const struct pam_message **m,
                  struct pam_response **r, void *data)
{
    (void)n; (void)m; (void)r; (void)data;
    return PAM_CONV_ERR;
}

int main(int argc, char **argv)
{
    pam_handle_t *p = NULL;
    const struct pam_conv conv = { reject, NULL };
    const char *bus = getenv("DBUS_SESSION_BUS_ADDRESS");
    if (argc != 2 || setenv("DBUS_SYSTEM_BUS_ADDRESS",
                            bus ? bus : "unix:path=/dev/null/unavailable", 1))
        return 1;
    int rc = pam_start_confdir("t1-failure", "nobody", &conv, argv[1], &p);
    if (rc != PAM_SUCCESS)
        return 2;
    rc = pam_authenticate(p, 0);
    printf("isolated PAM result: %d\n", rc);
    return pam_end(p, rc) != PAM_SUCCESS || rc != PAM_AUTH_ERR;
}
