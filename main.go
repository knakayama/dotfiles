package main

import (
	"bytes"
	"flag"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
)

func filesFrom(pattern string, expr string) []string {
	var files []string

	matches, err := filepath.Glob(pattern)
	if err != nil {
		log.Fatalln("Can't glob files")
	}

	excludes, err := regexp.Compile(expr)
	if err != nil {
		log.Fatalln("Can't compile regexp obj")
	}

	for _, match := range matches {
		if !excludes.MatchString(match) {
			files = append(files, match)
		}
	}

	return files
}

func files() []string {
	var files []string

	files = append(
		files,
		filesFrom("./.*", "^\\.git($|ignore|modules)|\\.config|^\\.agents$")...)
	files = append(
		files,
		filesFrom("./.config/*", "karabiner$")...)
	files = append(
		files,
		"./.ipython/profile_default/ipython_config.py")

	return files
}

func appendPath(path string, pathes []string) []string {
	var files []string

	for _, p := range pathes {
		files = append(files, filepath.Join(path, p))
	}

	return files

}

func userHomeDir() string {
	home, err := os.UserHomeDir()
	if err != nil {
		log.Fatalln("Can't get home directory")
	}

	return home
}

func getWd() string {
	wd, err := os.Getwd()
	if err != nil {
		log.Fatalln("Can't get the working directory")
	}

	return wd
}

func clean() {
	home := userHomeDir()

	for _, file := range appendPath(home, files()) {
		if err := os.Remove(file); err != nil {
			log.Printf("Failed to remove %s\n", file)
		} else {
			log.Printf("%s removed\n", file)
		}
	}

	cleanAgents(home, getWd())
}

const agentsDir = ".agents"
const skillsDir = ".agents/skills"

func agentFiles() []string {
	return filesFrom(".agents/*", "^\\.agents/skills$")
}

func agentSkills() []string {
	var skills []string
	for _, manifest := range filesFrom(".agents/skills/*/SKILL.md", "^$") {
		if info, err := os.Stat(manifest); err == nil && info.Mode().IsRegular() {
			skills = append(skills, filepath.Dir(manifest))
		}
	}
	return skills
}

func pointsTo(link, target string) bool {
	path, err := os.Readlink(link)
	if err != nil {
		return false
	}
	if !filepath.IsAbs(path) {
		path = filepath.Join(filepath.Dir(link), path)
	}
	return filepath.Clean(path) == target
}

func removeLink(link string) {
	if err := os.Remove(link); err != nil {
		log.Printf("Failed to remove %s: %v", link, err)
	} else {
		log.Printf("%s removed", link)
	}
}

func isDirectory(path string) bool {
	info, err := os.Lstat(path)
	return err == nil && info.IsDir()
}

func ensureAgentDir(home, wd, dir string) bool {
	path := filepath.Join(home, dir)
	// Replace old whole-directory links only if they point to this checkout.
	if pointsTo(path, filepath.Join(wd, dir)) {
		removeLink(path)
	}
	if err := os.Mkdir(path, 0755); err != nil && !isDirectory(path) {
		log.Printf("Cannot use %s as a directory: %v", path, err)
		return false
	}
	return true
}

func linkAgents(home, wd string) {
	if !ensureAgentDir(home, wd, agentsDir) {
		return
	}
	for _, file := range agentFiles() {
		linkFile(home, wd, file)
	}
	if skills := agentSkills(); len(skills) > 0 && ensureAgentDir(home, wd, skillsDir) {
		for _, skill := range skills {
			linkFile(home, wd, skill)
		}
	}
}

func cleanAgents(home, wd string) {
	for _, dir := range []string{agentsDir, skillsDir} {
		path := filepath.Join(home, dir)
		if pointsTo(path, filepath.Join(wd, dir)) {
			removeLink(path)
			return
		}
		if !isDirectory(path) {
			return
		}
		entries, err := os.ReadDir(path)
		if err != nil {
			log.Printf("Failed to read %s: %v", path, err)
			return
		}
		for _, entry := range entries {
			file := filepath.Join(dir, entry.Name())
			if file == filepath.FromSlash(skillsDir) {
				continue
			}
			link := filepath.Join(home, file)
			if pointsTo(link, filepath.Join(wd, file)) {
				removeLink(link)
			}
		}
	}
}

func copy(file string) {
	dstPath := filepath.Join(userHomeDir(), file)
	if _, err := os.Stat(dstPath); err == nil {
		log.Println("The file already exists. We expect the file doesn't exist.")
		return
	} else if os.IsNotExist(err) {
		log.Fatalln(err)
	}

	src, err := os.Open(filepath.Join(getWd(), file))
	if err != nil {
		log.Fatalln(err)
	}
	defer src.Close()

	dst, err := os.Create(dstPath)
	if err != nil {
		log.Fatalln(err)
	}
	defer dst.Close()

	if _, err := io.Copy(dst, src); err != nil {
		if os.IsExist(err) {
			log.Printf("%s already exists", file)
		} else {
			log.Fatalln(err)
		}
	}
}

func linkFile(home, wd, file string) {
	target := filepath.Join(wd, file)
	link := filepath.Join(home, file)
	if err := os.Symlink(target, link); err != nil {
		if !pointsTo(link, target) {
			log.Printf("Failed to make a symbolic link: %s: %v", file, err)
		}
	} else {
		log.Printf("Made a symbolic link: %s", file)
	}
}

func link() {
	home := userHomeDir()
	wd := getWd()
	for _, file := range files() {
		linkFile(home, wd, file)
	}
	linkAgents(home, wd)

	// FIX: karabiner does't support symlink?
	copy(".config/karabiner/karabiner.json")
}

func submodule() {
	cmd := exec.Command(
		"git",
		"submodule",
		"update",
		"--init",
		"--recursive",
	)
	var out bytes.Buffer
	cmd.Stdout = &out
	if err := cmd.Run(); err != nil {
		log.Fatalln(err)
	}
	fmt.Println(out.String())
}

func main() {
	cleanFlag := flag.Bool("clean", false, "Clean all symbolic links that the command has created")
	linkFlag := flag.Bool("link", false, "Create symbolic links")
	submoduleFlag := flag.Bool("submodule", false, "Download git submodules")
	flag.Parse()

	if flag.NFlag() > 1 {
		flag.PrintDefaults()
		os.Exit(1)
	}

	if *cleanFlag {
		clean()
		os.Exit(0)
	}

	if *linkFlag {
		link()
		os.Exit(0)
	}

	if *submoduleFlag {
		submodule()
		os.Exit(0)
	}

	flag.PrintDefaults()
	os.Exit(1)
}
