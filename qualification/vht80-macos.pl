#!/usr/bin/perl
# SPDX-License-Identifier: MIT
# Read-only Apple80211 request layout adapted from Julien Roncaglia's
# brcmfmac-country-tables at 9a4597995b03f5d71829be6212a407e5442c405d.
# Copyright (c) 2026 Julien Roncaglia
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
use strict;
use warnings;
use Socket qw(AF_INET SOCK_DGRAM);

# No arguments, scans, country selection, channel changes or power commands.
# SIOCGA80211, card-specific WLC_GET_REVINFO and WLC_GET_VAR only.
sub read_driver {
    my ($sock, $iface, $key) = @_;
    my %length = (board => 128, country => 12, chanspecs => 1536, chanspec => 32);
    die "Unsupported query\n" unless exists $length{$key};
    my $buf = pack("a$length{$key}", $key eq 'board' ? '' : "$key\0");
    my $request = pack('a16 L l L x4 P', $iface, 0xffffffff,
                       $key eq 'board' ? 98 : 262, length($buf), $buf);
    return undef unless ioctl($sock, 0xc02869c9, $request);
    return $buf;
}

sub summary {
    my ($country, $list, $current) = @_;
    my ($abbrev, $rev, $ccode) = unpack('Z4 l Z4', $country);
    die "Active country is not FR or reply is unavailable\n"
        unless $abbrev eq 'FR' && $ccode =~ /\A[A-Z0-9]{2,3}\z/;
    my ($count, @values) = unpack('L L*', $list);
    die "Invalid channel list\n" if !$count || $count > @values;
    my @wide = grep { ($_ & 0xf800) == 0xe000 } @values[0 .. $count - 1];
    my @target = grep { ($_ & 255) == 106 } @wide;
    printf "country_abbrev=FR ccode=%s rev=%d total=%u raw80=%u center106=%u\n",
        $ccode, $rev, $count, scalar(@wide), scalar(@target);
    printf "chanspec=0x%04x\n", unpack('S', $current) if defined $current;
}

sub main {
    die "Requires macOS on Intel, no arguments\n" unless $^O eq 'darwin' && !@ARGV;
    my $model = qx{/usr/sbin/sysctl -n hw.model};
    chomp $model;
    die "Requires MacBookPro14,3\n" unless $model eq 'MacBookPro14,3';
    socket(my $sock, AF_INET, SOCK_DGRAM, 0) or die "Socket unavailable\n";
    for my $iface (split ' ', qx{/sbin/ifconfig -l}) {
        next unless $iface =~ /\Aen[0-9]+\z/;
        my $ids = read_driver($sock, $iface, 'board') // next;
        my @id = unpack('L7', $ids);
        next unless $id[0] == 0x14e4 && $id[1] == 0x43ba &&
                    $id[6] == 0x106b && $id[5] == 0x0173;
        my $country = read_driver($sock, $iface, 'country') // die "Country unavailable\n";
        my $list = read_driver($sock, $iface, 'chanspecs') // die "Channel list unavailable\n";
        my $spec = read_driver($sock, $iface, 'chanspec');
        my $after = read_driver($sock, $iface, 'country') // die "Country unavailable\n";
        die "Country changed, discard sample\n" unless $country eq $after;
        summary($country, $list, $spec);
        return;
    }
    die "No matching board or driver access denied. Keep macOS protections enabled.\n";
}
main() unless caller;
1;
