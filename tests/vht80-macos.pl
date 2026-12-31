# SPDX-License-Identifier: MIT
use strict;
use warnings;
require './qualification/vht80-macos.pl';
my $out = '';
open my $sink, '>', \$out or die "$!";
{
    local *STDOUT = $sink;
    my $fr = pack("a4 l a4", "FR", 0, "FR");
    my $list = pack("L*", 5, 0xd866, 0xe06a, 0xe16a, 0xe26a, 0xe36a);
    summary($fr, $list, pack("L", 0xd866));
    die "Incorrect summary" unless $out =~ /total=5 raw80=4 center106=4\nchanspec=0xd866\n/;
    eval { summary($fr, pack("L*", 2, 0xd866), undef) };
    die "Missing list guard" unless $@ =~ /Invalid channel list/;
    eval { summary(pack("a4 l a4", "00", 0, "00"), $list, undef) };
    die "Missing country guard" unless $@ =~ /Active country/;
}
print "macOS summary parser passed on synthetic inputs\n";
