// Package version holds the PLAIN version number.
package version

// Version is the PLAIN release this interpreter belongs to.
//
// Keep it in step with __version__ in plain_ide/__init__.py. The release
// scripts also set it from the version they are given:
//
//	go build -ldflags "-X plain/internal/version.Version=1.2.3" ./cmd/plain
var Version = "1.0.1"
