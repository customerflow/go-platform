// Package buildinfo reports how the running binary was built: the version of
// the main module, the version control revision and commit time it was built
// from, whether that tree had uncommitted changes, and the Go toolchain used.
//
// The facts come from the build information the Go command embeds in every
// binary, read through [runtime/debug.ReadBuildInfo]. Nothing is set at link
// time and the package keeps no state. Start with [Read], which returns an
// [Info].
//
// A fact the build did not record is reported as a fixed value instead of an
// error: Version is "devel", Revision and GoVersion are "", Time is the zero
// time and Modified is false. By default the version control stamp is absent
// from binaries built by "go test" and "go run", and from builds made outside
// a repository or with -buildvcs=false. The package does not depend on which
// version control system produced the stamp.
package buildinfo
