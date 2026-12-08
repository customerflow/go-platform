package buildinfo

import (
	"runtime/debug"
	"time"
)

// develVersion is the Version reported when the build carries no main module
// version.
const develVersion = "devel"

// Info describes how the running binary was built.
//
// A fact that the build did not record has a fixed value, named on each
// field, instead of an error. The zero Info is not a value that [Read]
// returns, because Version is never empty.
type Info struct {
	// Version is the version of the main module as the Go command recorded
	// it: a tag such as v1.2.3 or a pseudo-version, including any suffix
	// such as +dirty. It is "devel" when the build has no version, and is
	// never empty.
	Version string

	// Revision is the full identifier of the commit the binary was built
	// from, as the version control system reports it. It is "" when the
	// build was not stamped with version control information.
	Revision string

	// Time is the time of that commit, not the time of the build, in UTC.
	// It is the zero time when the build was not stamped or the recorded
	// time is not in RFC 3339 form.
	Time time.Time

	// Modified reports whether the binary was built from a tree with
	// uncommitted changes, in which case Revision alone does not identify
	// the source. It is false when the build was not stamped.
	Modified bool

	// GoVersion is the version of the Go toolchain that built the binary,
	// such as go1.27.0. It is "" when build information is unavailable.
	GoVersion string
}

// Read returns the build information embedded in the running binary.
//
// It never fails. When the binary carries no build information, Version is
// "devel" and every other field has its zero value. When the binary carries
// no version control stamp, which is the default for "go test" and "go run"
// and the result of -buildvcs=false, Revision is "", Time is the zero time
// and Modified is false. Read is safe for concurrent use.
func Read() Info {
	return fromBuildInfo(debug.ReadBuildInfo())
}

// fromBuildInfo maps the result of [debug.ReadBuildInfo] to an Info. It does
// no I/O and depends only on its arguments. A false ok or a nil bi means that
// no build information is available.
func fromBuildInfo(bi *debug.BuildInfo, ok bool) Info {
	info := Info{Version: develVersion}
	if !ok || bi == nil {
		return info
	}

	// The Go command writes "(devel)" when it has no version for the main
	// module. An empty version is treated the same way.
	if v := bi.Main.Version; v != "" && v != "(devel)" {
		info.Version = v
	}
	info.GoVersion = bi.GoVersion

	// The vcs.* keys are the same for every version control system the Go
	// command supports, so the "vcs" setting itself is not consulted.
	for _, s := range bi.Settings {
		switch s.Key {
		case "vcs.revision":
			info.Revision = s.Value
		case "vcs.time":
			// A time that does not parse is an unknown time, not a
			// failure: the error is dropped and Time stays zero. A time
			// written with an offset is converted to UTC, so that equal
			// instants give equal values on every host.
			if t, err := time.Parse(time.RFC3339, s.Value); err == nil {
				info.Time = t.UTC()
			}
		case "vcs.modified":
			info.Modified = s.Value == "true"
		}
	}
	return info
}
