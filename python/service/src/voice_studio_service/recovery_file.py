"""Create a recovery bundle exclusively with owner-only access from the first write."""

import os


def write_recovery_file(path, data):
    if os.name == "nt":
        fd = _windows_private_fd(path)
    else:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _windows_private_fd(path):
    import ctypes as ct
    import msvcrt
    from ctypes import wintypes as wt

    if ":" in path.name or path.is_reserved():
        raise ValueError("Use a regular Windows file for the recovery bundle")

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    security = ct.WinDLL("advapi32", use_last_error=True)

    class SecurityAttributes(ct.Structure):
        _fields_ = [
            ("length", wt.DWORD),
            ("descriptor", wt.LPVOID),
            ("inherit_handle", wt.BOOL),
        ]

    kernel.CreateFileW.argtypes = (
        wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.POINTER(SecurityAttributes),
        wt.DWORD, wt.DWORD, wt.HANDLE,
    )
    kernel.CreateFileW.restype = wt.HANDLE
    kernel.GetCurrentProcess.restype = wt.HANDLE
    kernel.CloseHandle.argtypes = (wt.HANDLE,)
    kernel.LocalFree.argtypes = (wt.HLOCAL,)
    kernel.LocalFree.restype = wt.HLOCAL
    kernel.GetVolumeInformationByHandleW.argtypes = (
        wt.HANDLE, wt.LPWSTR, wt.DWORD, wt.LPDWORD, wt.LPDWORD,
        wt.LPDWORD, wt.LPWSTR, wt.DWORD,
    )
    security.OpenProcessToken.argtypes = (wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))
    security.GetTokenInformation.argtypes = (
        wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD, wt.LPDWORD,
    )
    security.ConvertSidToStringSidW.argtypes = (wt.LPVOID, ct.POINTER(wt.LPWSTR))
    security.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = (
        wt.LPCWSTR, wt.DWORD, ct.POINTER(wt.LPVOID), wt.LPDWORD,
    )

    token = wt.HANDLE()
    token_query = 0x0008
    if not security.OpenProcessToken(kernel.GetCurrentProcess(), token_query, ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        token_user = 1
        size = wt.DWORD()
        security.GetTokenInformation(token, token_user, None, 0, ct.byref(size))
        if not size.value:
            raise ct.WinError(ct.get_last_error())
        user = ct.create_string_buffer(size.value)
        if not security.GetTokenInformation(token, token_user, user, size, ct.byref(size)):
            raise ct.WinError(ct.get_last_error())
        sid = wt.LPWSTR()
        # TOKEN_USER starts with SID_AND_ATTRIBUTES, whose first member is the SID pointer.
        user_sid = ct.cast(user, ct.POINTER(wt.LPVOID)).contents
        if not security.ConvertSidToStringSidW(user_sid, ct.byref(sid)):
            raise ct.WinError(ct.get_last_error())
        try:
            owner = sid.value
        finally:
            kernel.LocalFree(ct.cast(sid, wt.HLOCAL))
    finally:
        kernel.CloseHandle(token)

    descriptor = wt.LPVOID()
    # Explicit owner, protected DACL, one full-control ACE for the current user.
    if not security.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        f"O:{owner}D:P(A;;FA;;;{owner})", 1, ct.byref(descriptor), None
    ):
        raise ct.WinError(ct.get_last_error())
    try:
        attributes = SecurityAttributes(ct.sizeof(SecurityAttributes), descriptor, False)
        generic_write, create_new, normal_file = 0x40000000, 1, 0x0080
        handle = kernel.CreateFileW(
            os.fspath(path), generic_write, 0, ct.byref(attributes), create_new, normal_file, None
        )
        if handle == wt.HANDLE(-1).value:
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(descriptor)

    try:
        flags = wt.DWORD()
        if not kernel.GetVolumeInformationByHandleW(
            handle, None, 0, None, None, ct.byref(flags), None, 0
        ):
            raise ct.WinError(ct.get_last_error())
        file_persistent_acls = 0x00000008
        if not flags.value & file_persistent_acls:
            raise OSError("Recovery bundles require a Windows filesystem that enforces ACLs")
        return msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        path.unlink(missing_ok=True)
        raise
