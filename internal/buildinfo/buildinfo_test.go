package buildinfo

import (
	"runtime"
	"runtime/debug"
	"testing"
	"time"
)

// Values shared by the constructed inputs. The revision has the shape of a
// full commit hash; it names no real commit.
const (
	testModule    = "github.com/customerflow/go-platform"
	testRevision  = "3f2a9c1d5e7b8a6f4c0d1e2b3a4c5d6e7f8091a2"
	testGoVersion = "go1.27.4"
)

// buildSettings returns settings that say nothing about version control. They
// are the ones the Go command records in this package's own test binary.
func buildSettings() []debug.BuildSetting {
	return []debug.BuildSetting{
		{Key: "-buildmode", Value: "exe"},
		{Key: "-compiler", Value: "gc"},
		{Key: "-race", Value: "true"},
		{Key: "CGO_ENABLED", Value: "1"},
		{Key: "CGO_CFLAGS", Value: ""},
		{Key: "CGO_CPPFLAGS", Value: ""},
		{Key: "CGO_CXXFLAGS", Value: ""},
		{Key: "CGO_LDFLAGS", Value: ""},
		{Key: "GOARCH", Value: "amd64"},
		{Key: "GOOS", Value: "linux"},
		{Key: "GOAMD64", Value: "v1"},
	}
}

func TestFromBuildInfo(t *testing.T) {
	t.Parallel()

	commitTime := time.Date(2026, time.December, 7, 10, 15, 30, 0, time.UTC)

	tests := []struct {
		name string
		bi   *debug.BuildInfo
		ok   bool
		want Info
	}{
		{
			name: "not available",
			bi:   nil,
			ok:   false,
			want: Info{Version: "devel"},
		},
		{
			name: "nil info reported as available",
			bi:   nil,
			ok:   true,
			want: Info{Version: "devel"},
		},
		{
			name: "info present but not ok",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule, Version: "v1.2.3"},
				Settings: []debug.BuildSetting{
					{Key: "vcs", Value: "git"},
					{Key: "vcs.revision", Value: testRevision},
					{Key: "vcs.time", Value: "2026-12-07T10:15:30Z"},
					{Key: "vcs.modified", Value: "true"},
				},
			},
			ok:   false,
			want: Info{Version: "devel"},
		},
		{
			// What the Go command embeds in this package's test binary: the
			// placeholder version and no VCS settings.
			name: "test binary",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Path:      testModule + "/internal/buildinfo.test",
				Main:      debug.Module{Path: testModule, Version: "(devel)"},
				Settings:  buildSettings(),
			},
			ok:   true,
			want: Info{Version: "devel", GoVersion: testGoVersion},
		},
		{
			// The placeholder version does not depend on the VCS stamp: the
			// rest of the stamp is still reported.
			name: "devel placeholder",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule, Version: "(devel)"},
				Settings: []debug.BuildSetting{
					{Key: "vcs.revision", Value: testRevision},
					{Key: "vcs.time", Value: "2026-12-07T10:15:30Z"},
					{Key: "vcs.modified", Value: "false"},
				},
			},
			ok: true,
			want: Info{
				Version:   "devel",
				Revision:  testRevision,
				Time:      commitTime,
				GoVersion: testGoVersion,
			},
		},
		{
			name: "tagged clean",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Path:      testModule + "/cmd/example",
				Main:      debug.Module{Path: testModule, Version: "v1.2.3"},
				Settings: append(buildSettings(),
					debug.BuildSetting{Key: "vcs", Value: "git"},
					debug.BuildSetting{Key: "vcs.revision", Value: testRevision},
					debug.BuildSetting{Key: "vcs.time", Value: "2026-12-07T10:15:30Z"},
					debug.BuildSetting{Key: "vcs.modified", Value: "false"},
				),
			},
			ok: true,
			want: Info{
				Version:   "v1.2.3",
				Revision:  testRevision,
				Time:      commitTime,
				GoVersion: testGoVersion,
			},
		},
		{
			// A build from uncommitted changes in a repository that is not
			// Git. The time carries an offset and names the same instant as
			// commitTime. The Go version is not a plain release name.
			name: "pseudo dirty",
			bi: &debug.BuildInfo{
				GoVersion: "go1.27.4 X:example",
				Path:      testModule + "/cmd/example",
				Main: debug.Module{
					Path:    testModule,
					Version: "v0.0.0-20261207101530-3f2a9c1d5e7b+dirty",
				},
				Settings: append(buildSettings(),
					debug.BuildSetting{Key: "vcs", Value: "hg"},
					debug.BuildSetting{Key: "vcs.revision", Value: testRevision},
					debug.BuildSetting{Key: "vcs.time", Value: "2026-12-07T11:15:30+01:00"},
					debug.BuildSetting{Key: "vcs.modified", Value: "true"},
				),
			},
			ok: true,
			want: Info{
				Version:   "v0.0.0-20261207101530-3f2a9c1d5e7b+dirty",
				Revision:  testRevision,
				Time:      commitTime,
				Modified:  true,
				GoVersion: "go1.27.4 X:example",
			},
		},
		{
			// Build information with no settings at all and an empty main
			// module version.
			name: "no vcs settings",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule},
			},
			ok:   true,
			want: Info{Version: "devel", GoVersion: testGoVersion},
		},
		{
			// A time that is not RFC 3339 and a flag that is not exactly
			// "true" are dropped; every other field is still reported.
			name: "malformed values",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule, Version: "v1.2.3"},
				Settings: append(buildSettings(),
					debug.BuildSetting{Key: "vcs", Value: "git"},
					debug.BuildSetting{Key: "vcs.revision", Value: testRevision},
					debug.BuildSetting{Key: "vcs.time", Value: "2026-12-07 10:15:30"},
					debug.BuildSetting{Key: "vcs.modified", Value: "True"},
				),
			},
			ok: true,
			want: Info{
				Version:   "v1.2.3",
				Revision:  testRevision,
				GoVersion: testGoVersion,
			},
		},
		{
			name: "modified numeric",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule, Version: "v1.2.3"},
				Settings: []debug.BuildSetting{
					{Key: "vcs.revision", Value: testRevision},
					{Key: "vcs.time", Value: "2026-12-07T10:15:30Z"},
					{Key: "vcs.modified", Value: "1"},
				},
			},
			ok: true,
			want: Info{
				Version:   "v1.2.3",
				Revision:  testRevision,
				Time:      commitTime,
				GoVersion: testGoVersion,
			},
		},
		{
			name: "modified word",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule, Version: "v1.2.3"},
				Settings: []debug.BuildSetting{
					{Key: "vcs.revision", Value: testRevision},
					{Key: "vcs.time", Value: "2026-12-07T10:15:30Z"},
					{Key: "vcs.modified", Value: "yes"},
				},
			},
			ok: true,
			want: Info{
				Version:   "v1.2.3",
				Revision:  testRevision,
				Time:      commitTime,
				GoVersion: testGoVersion,
			},
		},
		{
			name: "time missing",
			bi: &debug.BuildInfo{
				GoVersion: testGoVersion,
				Main:      debug.Module{Path: testModule, Version: "v1.2.3"},
				Settings: []debug.BuildSetting{
					{Key: "vcs.revision", Value: testRevision},
					{Key: "vcs.modified", Value: "true"},
				},
			},
			ok: true,
			want: Info{
				Version:   "v1.2.3",
				Revision:  testRevision,
				Modified:  true,
				GoVersion: testGoVersion,
			},
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			t.Parallel()

			got := fromBuildInfo(tt.bi, tt.ok)

			if got.Version != tt.want.Version {
				t.Errorf("Version = %q, want %q", got.Version, tt.want.Version)
			}
			if got.Revision != tt.want.Revision {
				t.Errorf("Revision = %q, want %q", got.Revision, tt.want.Revision)
			}
			if !got.Time.Equal(tt.want.Time) {
				t.Errorf("Time = %v, want %v", got.Time, tt.want.Time)
			}
			// Whatever offset the stamp was written with, Time is in UTC,
			// so the result does not depend on the host's time zone.
			if loc := got.Time.Location(); loc != time.UTC {
				t.Errorf("Time location = %v, want UTC", loc)
			}
			if got.Modified != tt.want.Modified {
				t.Errorf("Modified = %t, want %t", got.Modified, tt.want.Modified)
			}
			if got.GoVersion != tt.want.GoVersion {
				t.Errorf("GoVersion = %q, want %q", got.GoVersion, tt.want.GoVersion)
			}
		})
	}
}

// TestRead runs Read against the build information of the test binary itself.
// A panic in Read fails the test.
func TestRead(t *testing.T) {
	t.Parallel()

	got := Read()

	if got.Version == "" {
		t.Error(`Read().Version is empty, want a version or "devel"`)
	}
	if want := runtime.Version(); got.GoVersion != want {
		t.Errorf("Read().GoVersion = %q, want %q", got.GoVersion, want)
	}
}
