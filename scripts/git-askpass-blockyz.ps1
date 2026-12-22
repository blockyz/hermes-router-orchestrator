param($prompt)
if ($prompt -match "[Uu]sername") {
    Write-Output "blockyz"
} elseif ($prompt -match "[Pp]assword") {
    $token = gh auth token --hostname github.com --user blockyz 2>$null
    if ($token) {
        Write-Output $token
    } else {
        Write-Error "blockyz account unavailable"
        exit 1
    }
} else {
    exit 0
}
