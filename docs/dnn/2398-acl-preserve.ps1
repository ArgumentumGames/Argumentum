<#
.SYNOPSIS
  #2398 - capture and restore the security descriptor of a file (owner, group, inheritance, explicit rules).

.DESCRIPTION
  Not a script to run: two functions, loaded by dot-sourcing, shared by three scripts so that ONE
  implementation is exercised by the bench:
    - 2398-remede-codedom.ps1 (the write of web.config) ;
    - 2398-acl-autotest.ps1 (the bench of these two functions, no webroot needed) ;
    - 2398-controle-autotest.ps1 (calls that bench).

  Why. [System.IO.File]::Replace does NOT keep the descriptor of the target when the target inherits
  its rights from its directory: the result carries the descriptor of the temporary file, i.e. the
  inheritance of the directory the temporary file was created in. Measured on the production the
  2026-11-29 (web2, review of PR #2427): the served web.config went from 6 entries of rights to 4,
  with NO entry of the application pool, and its owner became BUILTIN\Administrators. Reproduced
  off production (disposable files, 7 ways of writing, 2 runtimes): the three File.Replace arms
  lose the rights and the owner of an INHERITED target ; a target with a PROTECTED descriptor
  (explicit DACL) keeps them, as do WriteAllBytes in place and Copy-Item -Force onto the existing
  file.

  The fingerprint is computed on the ACL object, not on the SDDL text: owner SID, group SID,
  protection flag and the sorted rules (SID | rights mask | type | inherited). It does not depend
  on the language of the machine, nor on the order in which the system stores the entries.

  Nothing here prints a secret. Nothing here writes unless Restore-FileDescriptor is called.
#>

function Get-FileDescriptor {
    <#
      .SYNOPSIS
        Reads the security descriptor of a file: the ACL object (for the restore) and a fingerprint.
      .OUTPUTS
        object : Acl, Sddl, Sha256, Owner, Group, Protected, RuleCount, ExplicitCount, InheritedCount
    #>
    param([Parameter(Mandatory = $true)][string]$Path)
    $acl = Get-Acl -LiteralPath $Path
    $ownerSid = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
    $groupSid = $acl.GetGroup([System.Security.Principal.SecurityIdentifier]).Value
    $rules = @($acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier]) | ForEach-Object {
            '{0}|{1}|{2}|{3}' -f $_.IdentityReference.Value, [long]$_.FileSystemRights, [int]$_.AccessControlType, [int]$_.IsInherited
        } | Sort-Object)
    $text = 'O=' + $ownerSid + '|G=' + $groupSid + '|P=' + [int]$acl.AreAccessRulesProtected + '|' + ($rules -join ';')
    $h = [System.Security.Cryptography.SHA256]::Create()
    try {
        $sha = ([System.BitConverter]::ToString($h.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($text))) -replace '-', '').ToLowerInvariant()
    } finally { $h.Dispose() }
    $explicit = @($rules | Where-Object { $_ -match '\|0$' }).Count
    [pscustomobject]@{
        Path           = $Path
        Acl            = $acl
        Sddl           = $acl.Sddl
        Sha256         = $sha
        Owner          = $acl.Owner
        Group          = $acl.Group
        Protected      = [bool]$acl.AreAccessRulesProtected
        RuleCount      = $rules.Count
        ExplicitCount  = $explicit
        InheritedCount = ($rules.Count - $explicit)
    }
}

function Restore-FileDescriptor {
    <#
      .SYNOPSIS
        Puts back on the file the descriptor captured BEFORE the write.
      .DESCRIPTION
        Whatever the descriptor is now (that of a temporary file, of another directory), the result
        carries : the owner and the group of the capture, the inheritance of the capture (protected
        or not) and EXACTLY the explicit rules of the capture. The inherited rules come again from
        the directory of the file.
        NOTHING is written when the descriptor is already the one captured (a protected target
        keeps its descriptor through File.Replace) - and that matters, measured 2026-11-29 on
        Windows PowerShell 5.1 and PowerShell 7.6, in a session that is not elevated : once a file
        carries a PROTECTED descriptor, any further writing of its rights is refused with
        "PrivilegeNotHeldException : SeSecurityPrivilege" (the protected descriptor keeps its
        "auto-inherited" mark, and the system requires the same mark on the audit part). The
        restoration of an INHERITED descriptor (the production case) is not concerned : it is the
        ordinary write of a non-protected descriptor. A protected descriptor that would have been
        LOST can therefore be put back only from an elevated session.
        Throws on the first step that fails: the caller decides (it has the backup).
      .PARAMETER Descriptor0
        The object returned by Get-FileDescriptor before the write.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)]$Descriptor0
    )
    $now = Get-FileDescriptor -Path $Path
    if (Test-FileDescriptorEqual $Descriptor0 $now) { return }   # nothing was lost : no write, no privilege
    $acl0 = $Descriptor0.Acl
    $acl1 = New-Object System.Security.AccessControl.FileSecurity
    # 1. inheritance as captured : protected (no inherited rule) or inherited again from the directory
    $acl1.SetAccessRuleProtection($acl0.AreAccessRulesProtected, $false)
    # 2. the explicit rules of the capture are rebuilt one by one (never an inherited object)
    foreach ($r in @($acl0.GetAccessRules($true, $false, [System.Security.Principal.SecurityIdentifier]))) {
        [void]$acl1.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($r.IdentityReference, $r.FileSystemRights, $r.InheritanceFlags, $r.PropagationFlags, $r.AccessControlType)))
    }
    # 3. owner and group as captured (needs the elevation when the caller is not the owner)
    $acl1.SetOwner($acl0.GetOwner([System.Security.Principal.SecurityIdentifier]))
    $acl1.SetGroup($acl0.GetGroup([System.Security.Principal.SecurityIdentifier]))
    Set-Acl -LiteralPath $Path -AclObject $acl1
}

function Invoke-FileReplacePreservingDescriptor {
    <#
      .SYNOPSIS
        Replaces the target by the temporary file (atomic) and puts back the descriptor of the target.
      .DESCRIPTION
        This is THE way the remedy writes web.config, for the write AND for the automatic rollback.
        Throws when the replace fails (the target is then untouched) or when the descriptor could
        not be put back as it was (the caller holds the backup and decides). Nothing is printed.
        The descriptor is read again right after the replace : when it is still the one captured
        (protected target) no right is written at all.
      .PARAMETER TempFile
        Holds the whole future content: it must live outside the served tree. Consumed by the replace.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$TempFile,
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)]$Descriptor0
    )
    [System.IO.File]::Replace($TempFile, $Path, [NullString]::Value)
    Restore-FileDescriptor -Path $Path -Descriptor0 $Descriptor0
    $d1 = Get-FileDescriptor -Path $Path
    if (-not (Test-FileDescriptorEqual $Descriptor0 $d1)) { throw ('le descripteur de securite apres l ecriture n est pas celui d avant (' + $d1.RuleCount + ' regle(s), protege ' + $d1.Protected + ') au lieu de (' + $Descriptor0.RuleCount + ' regle(s), protege ' + $Descriptor0.Protected + ')') }
}

function Test-FileDescriptorEqual {
    <#
      .SYNOPSIS
        True when the two descriptors carry the same owner, group, inheritance and rules.
    #>
    param($A, $B)
    if (-not $A -or -not $B) { return $false }
    return ($A.Sha256 -ceq $B.Sha256)
}
