// SPDX-License-Identifier: MIT
// Negative-only test fixture for the private Bubblewrap stack.
#include <security/pam_modules.h>
#include <stdio.h>
PAM_EXTERN int pam_sm_authenticate(pam_handle_t *p, int flags, int argc,
                                    const char **argv)
{
    (void)p; (void)flags; (void)argc; (void)argv;
    puts("PAM_MAXTRIES fixture");
    return PAM_MAXTRIES;
}
