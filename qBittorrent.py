import requests
from concurrent.futures import ThreadPoolExecutor

class qBittorrent:
    """
    This class represents a qBittorrent API client.
    Documentation of the API can be found here:
    https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-(qBittorrent-5.0)
    """

    def __init__(self, server: str, port: str, username: str, password: str):
        self.server = server
        self.port = port
        self.username = username
        self.password = password
        self.url = f"http://{self.server}:{self.port}/api/v2/"

        try:
            self.cookies = self.login().cookies
        except requests.exceptions.RequestException as e:
            print(f"Encountered an unhandled exception when logging in: {e}")
            raise ValueError("Please check your sever address and port, and confirm your username and password.")

    def _make_api_call(self, method: str, endpoint: str, **kwargs) -> requests.models.Response:
        """
        Makes an HTTP GET or POST request to the qBittorrent WebUI API.

        :param method: HTTP method to use — "GET" or "POST".
        :param endpoint: API endpoint path appended to the base URL (e.g. "torrents/info").
        :param kwargs: Additional keyword arguments are forwarded to the underlying requests call
            (e.g. params, data, json).
        :return: The HTTP response object.
        :rtype: requests.Response
        :raises ValueError: If an unsupported HTTP method is given, or if the API returns a
            non-200 status code.
        """
        api_options = {"cookies": self.cookies if hasattr(self, "cookies") else None} | kwargs

        if method == "GET":
            res = requests.get(url=self.url + endpoint, **api_options)
        elif method == "POST":
            res = requests.post(url=self.url + endpoint, **api_options)
        else:
            raise ValueError("Invalid HTTP method specified.")

        if res.status_code != 200:
            self._handle_api_error(res)
            return requests.models.Response()

        return res

    def _handle_api_error(self, res: requests.models.Response) -> None:
        print(f"API call failed with status code {res.status_code}.")
        print(f"Response content: {res.text}")
        raise ValueError(f"API call failed with status code {res.status_code}.")

    # -----------------------------------------------------------------
    # Authentication API Methods:
    # -----------------------------------------------------------------
    def login(self) -> requests.models.Response:
        """
        Sends a POST request to authenticate a user.

        This method is used to log in a user by sending their credentials in a POST
        request to the authentication endpoint.

        :return: Response object resulting from the POST request.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="auth/login",
                                   data={"username": self.username, "password": self.password})

    def logout(self) -> requests.models.Response:
        """
        Logs out the current authenticated session by sending a POST request to the
        logout endpoint with the session cookies.

        :return: The response object from the logout request.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="auth/logout")

    # -----------------------------------------------------------------
    # Application API Methods:
    # -----------------------------------------------------------------
    def get_application_version(self) -> str:
        """
        Fetches the current application version from the server.

        The method sends an HTTP GET request to the application's version endpoint,
        using the specified URL and associated cookies, and returns the version
        information as a string.

        :return: The application version as a string.
        :rtype: str
        """
        return self._make_api_call(method="GET", endpoint="app/version").text

    def get_api_version(self) -> str:
        """
        Returns the WebUI API version string (e.g. "2.0").

        :return: WebUI API version.
        :rtype: str
        """
        return self._make_api_call(method="GET", endpoint="app/webapiVersion").text

    def get_build_info(self) -> dict:
        """
        Returns build details including Qt, libtorrent, Boost, OpenSSL versions and bitness.

        :return: Build information.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="app/buildInfo").json()

    def shutdown_server(self) -> str:
        """
        Shuts down the qBittorrent application.

        :return: Empty response text on success.
        :rtype: str
        """
        return self._make_api_call(method="POST", endpoint="app/shutdown").text

    def get_preferences(self) -> dict:
        """
        Returns the application's current configuration settings, including locale, speed
        limits, ports, and security settings.

        :return: Application preferences.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="app/preferences").json()

    def set_preferences(self, preferences: dict) -> dict:
        """
        Updates application preferences. Only the fields to be changed need to be included.

        :param preferences: Partial or full preferences object with fields to update.
        :return: Updated preferences.
        :rtype: dict
        """
        return self._make_api_call(method="POST", endpoint="app/preferences",
                                   json=preferences).json()

    def get_default_save_path(self) -> str:
        """
        Returns the default directory path where torrents are saved.

        :return: Default save path.
        :rtype: str
        """
        return self._make_api_call(method="GET", endpoint="app/defaultSavePath").text

    def get_cookies(self) -> dict:
        """
        Returns stored cookies as a list of objects with name, domain, path, value, and
        expirationDate fields.

        :return: List of stored cookie objects.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="app/cookies").json()

    def set_cookies(self, cookies: dict) -> dict:
        """
        Stores cookies. Each element in the list specifies cookie properties; all fields
        are optional.

        :param cookies: List of cookie objects to store.
        :return: Response data.
        :rtype: dict
        """
        return self._make_api_call(method="POST", endpoint="app/setCookies",
                                   json=cookies).json()

    # -----------------------------------------------------------------
    # Log API Methods:
    # -----------------------------------------------------------------
    def get_log(self, normal: bool = True, info: bool = True, warning: bool = True,
                critical: bool = True, last_known_id: int = -1) -> dict:
        """
        Returns application log entries, optionally filtered by type. Each entry contains
        id, message, timestamp, and type.

        :param normal: Include normal messages.
        :param info: Include info messages.
        :param warning: Include warning messages.
        :param critical: Include critical messages.
        :param last_known_id: Exclude entries with id <= this value. Use -1 to return all.
        :return: List of log entry objects.
        :rtype: dict
        """
        api_params = {"normal": normal, "info": info, "warning": warning,
                      "critical": critical, "last_known_id": last_known_id}
        return self._make_api_call(method="GET", endpoint="log/main", params=api_params).json()

    def get_peer_log(self, last_known_id: int = -1) -> dict:
        """
        Returns peer log entries. Each entry contains id, ip, timestamp, blocked, and reason.

        :param last_known_id: Exclude entries with id <= this value. Use -1 to return all.
        :return: List of peer log entry objects.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="log/peers",
                                   params={"last_known_id": last_known_id}).json()

    # -----------------------------------------------------------------
    # Sync API Methods:
    # -----------------------------------------------------------------
    def get_sync_main_data(self, rid: int = 0) -> dict:
        """
        Returns state changes since the last request. The response includes torrents,
        categories, tags, and server state. Pass the rid from the previous response to
        receive only incremental updates; pass 0 to receive a full snapshot.

        :param rid: Response ID from the previous call. Use 0 for a full update.
        :return: Main data sync object with full or partial state.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="sync/maindata", params={"rid": rid},
                                   cookies=self.cookies).json()

    def get_torrent_peers(self, torrent_hash: str, rid: int = 0) -> dict:
        """
        Returns peer data for a specific torrent. Pass the rid from the previous response
        to receive only incremental updates; pass 0 for a full snapshot.

        :param torrent_hash: Torrent torrent_hash.
        :param rid: Response ID from the previous call. Use 0 for a full update.
        :return: Peer sync data for the torrent.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="sync/torrentPeers",
                                   params={"hash": torrent_hash, "rid": rid}).json()

    # -----------------------------------------------------------------
    # Transfer Info API Methods:
    # -----------------------------------------------------------------
    def get_global_transfer_info(self) -> dict:
        """
        Returns global transfer statistics including download/upload speeds, limits, DHT
        node count, and connection status.

        :return: Global transfer info object.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="transfer/info").json()

    def get_alt_speed_limit_state(self) -> dict:
        """
        Returns whether alternative speed limits are currently enabled.

        :return: 1 if alternative speed limits are enabled, 0 otherwise.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="transfer/speedLimitsMode").json()

    def toggle_alt_speed_limits(self) -> requests.models.Response:
        """
        Toggles alternative speed limits on or off.

        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="transfer/toggleSpeedLimitsMode")

    def get_global_download_limit(self) -> dict:
        """
        Returns the global download speed limit in bytes per second. 0 means unlimited.

        :return: Download speed limit.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="transfer/downloadLimit").json()

    def set_global_download_limit(self, limit: int) -> requests.models.Response:
        """
        Sets the global download speed limit.

        :param limit: Download speed limit in bytes per second. 0 means unlimited.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="transfer/setDownloadLimit", data={"limit": limit})

    def get_global_upload_limit(self) -> dict:
        """
        Returns the global upload speed limit in bytes per second. 0 means unlimited.

        :return: Upload speed limit.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="transfer/uploadLimit").json()

    def set_global_upload_limit(self, limit: int) -> requests.models.Response:
        """
        Sets the global upload speed limit.

        :param limit: Upload speed limit in bytes per second. 0 means unlimited.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="transfer/setUploadLimit", data={"limit": limit})

    def set_ban_peers(self, peers: list) -> requests.models.Response:
        """
        Bans peers, preventing them from connecting. Peers are passed as a list of
        "host:port" strings.

        :param peers: List of peer addresses in "host:port" format.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="transfer/banPeers", data={"peers": "|".join(peers)})

    # -----------------------------------------------------------------
    # Torrent Management API Methods:
    # -----------------------------------------------------------------
    def get_torrents(self, filter: str = None, category: str = None, tag: str = None, sort: str = None,
                     reverse: str = None, limit: str = None, offset: str = None, hashes: str = None) -> dict:
        """
        Returns a list of torrents, optionally filtered. Each torrent object contains
        properties such as torrent_hash, name, state, progress, download/upload speeds, and sizes.

        :param filter: Filter by torrent state (e.g. "all", "downloading", "seeding",
            "completed", "paused", "active", "inactive", "resumed", "stalled",
            "stalled_uploading", "stalled_downloading", "errored").
        :param category: Filter by category name. Empty string returns uncategorised torrents.
        :param tag: Filter by tag. Empty string returns untagged torrents.
        :param sort: Sort torrents by given key. They can be sorted using any field of the response's JSON array
            as the sort key.
        :param reverse: Set to "true" to reverse the sort order.
        :param limit: Maximum number of torrents to return.
        :param offset: Offset from the first matching torrent. Negative values are offset
            from the end.
        :param hashes: Pipe-separated list of torrent hashes to filter by.
        :return: List of torrent info objects.
        :rtype: dict
        """
        params = {k: v for k, v in locals().items() if v is not None and k != "self"}
        return self._make_api_call(method="GET", endpoint="torrents/info", params=params).json()

    def get_torrent_info(self, torrent_hash: str) -> dict:
        """
        Returns detailed properties for a specific torrent, including save path, creation
        date, piece size, speeds, share ratio, and connection counts.

        :param torrent_hash: Torrent torrent_hash.
        :return: Torrent properties object.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint=f"torrents/properties", params={"hash": torrent_hash}).json()

    def get_torrent_trackers(self, torrent_hash: str) -> dict:
        """
        Returns the list of trackers for a torrent. Each entry contains url, status, tier,
        peer counts, and messages.

        :param torrent_hash: Torrent torrent_hash.
        :return: List of tracker objects.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="torrents/trackers", params={"hash": torrent_hash}).json()

    def get_torrent_web_seeds(self, torrent_hash: str) -> dict:
        """
        Returns the list of web seed URLs for a torrent.

        :param torrent_hash: Torrent torrent_hash.
        :return: List of web seed objects.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="torrents/webseeds", params={"hash": torrent_hash}).json()

    def get_torrent_contents(self, torrent_hash: str, indexes: str = "") -> dict:
        """
        Returns the file listing for a torrent. Each entry contains name, size, progress,
        priority, and piece ranges.

        :param torrent_hash: Torrent torrent_hash.
        :param indexes: Optional pipe-separated list of file indexes to retrieve.
        :return: List of file objects.
        :rtype: dict
        """
        params = {"hash": torrent_hash} | ({"indexes": indexes} if indexes else {})
        return self._make_api_call(method="GET", endpoint="torrents/files", params=params).json()

    def get_torrent_pieces_states(self, torrent_hash: str) -> dict:
        """
        Returns the download state of each piece in the torrent as an array of integers:
        0 (not downloaded), 1 (downloading), 2 (complete).

        :param torrent_hash: Torrent torrent_hash.
        :return: Array of piece state integers.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="torrents/pieceStates", params={"hash": torrent_hash}).json()

    def get_torrent_pieces_hashes(self, torrent_hash: str) -> dict:
        """
        Returns the SHA-1 torrent_hash for each piece of the torrent.

        :param torrent_hash: Torrent torrent_hash.
        :return: Array of piece torrent_hash strings.
        :rtype: dict
        """
        return self._make_api_call(method="GET", endpoint="torrents/pieceHashes", params={"hash": torrent_hash}).json()

    def pause_torrents(self, torrent_hash: str) -> requests.models.Response:
        """
        Pauses one or more torrents.

        :param torrent_hash: Pipe-separated torrent hashes, or "all" to pause every torrent.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="torrents/stop", data={"hashes": torrent_hash})

    def pause_all_torrents(self) -> requests.models.Response:
        """
        Pauses all torrents.

        :return: HTTP response.
        :rtype: requests.Response
        """
        torrent_hashes = [x["hash"] for x in self.get_torrents(filter="all")]
        return self.pause_torrents("|".join(torrent_hashes))

    def resume_torrents(self, torrent_hash: str) -> requests.models.Response:
        """
        Resumes one or more torrents.

        :param torrent_hash: Pipe-separated torrent hashes, or "all" to resume every torrent.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="torrents/start", data={"hashes": torrent_hash})

    def resume_all_torrents(self) -> requests.models.Response:
        """
        Resumes all torrents.

        :return: HTTP response.
        :rtype: requests.Response
        """
        torrent_hashes = [x["hash"] for x in self.get_torrents(filter="all")]
        return self.resume_torrents("|".join(torrent_hashes))

    def delete_torrents(self, torrent_hash: str, delete_files: bool = True) -> requests.models.Response:
        """
        Deletes one or more torrents.

        :param torrent_hash: Pipe-separated torrent hashes, or "all" to delete every torrent.
        :param delete_files: If set to True (default), the torrent files will be deleted, otherwise has no effect.
        :return: HTTP response.
        :rtype: requests.Response
        """
        params = {"hashes": torrent_hash, "deleteFiles": delete_files}
        return self._make_api_call(method="POST", endpoint="torrents/delete", data=params)

    def recheck_torrents(self, torrent_hash: str) -> requests.models.Response:
        """
        Triggers a piece-torrent_hash integrity check on one or more torrents.

        :param torrent_hash: Pipe-separated torrent hashes, or "all" to recheck every torrent.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="torrents/recheck", data={"hashes": torrent_hash})

    def reannounce_torrents(self, torrent_hash: str) -> requests.models.Response:
        """
        Forces an immediate re-announce to all trackers for one or more torrents.

        :param torrent_hash: Pipe-separated torrent hashes, or "all" to reannounce every torrent.
        :return: HTTP response.
        :rtype: requests.Response
        """
        return self._make_api_call(method="POST", endpoint="torrents/reannounce", data={"hashes": torrent_hash})

    def get_unregistered_torrents(self) -> list:
        """
        Returns torrents whose trackers are reporting them as unregistered. Tracker calls
        are made concurrently to minimise total request time.

        :return: List of torrent info objects with at least one tracker reporting "unregistered".
        :rtype: list
        """
        def is_unregistered(torrent) -> bool:
            trackers = self.get_torrent_trackers(torrent["hash"])
            return any("unregistered" in t["msg"].lower() for t in trackers)

        torrents = self.get_torrents()

        with ThreadPoolExecutor() as executor:
            results = executor.map(is_unregistered, torrents)

        return [t for t, unregistered in zip(torrents, results) if unregistered]


