/**
 * Calls `stop` once when the process that started this one is gone. Playwright holds the other end
 * of a web server's standard input while it runs, so the input ends when Playwright exits without
 * stopping its servers, for example when its process was killed.
 */
export function onParentExit(stop) {
  let stopped = false
  const once = () => {
    if (stopped) return
    stopped = true
    stop()
  }
  process.stdin.on('end', once)
  process.stdin.on('close', once)
  process.stdin.on('error', once)
  process.stdin.resume()
}
