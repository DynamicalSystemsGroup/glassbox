# THROWAWAY SPIKE (S0/WP7-U6): the sentinel listener of the containment check, INSIDE the container. Listens on the container's loopback and appends one
# line to the log for every connection made to it. usage: perl sentinel.pl <port> <log>
use strict;
use warnings;
use IO::Socket::INET;
my ($port, $log) = @ARGV;
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $port, Listen => 5, ReuseAddr => 1) or die "sentinel: cannot listen: $!";
print "sentinel listening\n";
$| = 1;
while (my $c = $l->accept) {
  open(my $f, '>>', $log) or die;
  print $f "connection from " . $c->peerhost . "\n";
  close $f;
  close $c;
}
