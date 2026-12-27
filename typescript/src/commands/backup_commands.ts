import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { validateSiteName } from './site_commands';

/**
 * F075 Site Backup, Restore & Clone core logic.
 *
 * Security invariants:
 * - Lists and verifies artifacts strictly inside `sites/<site>/private/backups` (canonical realpath containment).
 * - Verifies actual artifact existence and SHA-256 digest (never trusts exit code alone).
 * - Distinguishes DB-only vs full (`--with-files`) backups honestly.
 * - Refuses cloning a site onto itself or escaping authorized bench roots.
 */

export interface BackupArtifactEntry {
    readonly timestamp: string;
    readonly dbPath: string;
    readonly dbSizeBytes: number;
    readonly configBackupPath?: string;
    readonly publicFilesPath?: string;
    readonly privateFilesPath?: string;
    readonly hasFiles: boolean;
}

export interface BackupVerificationResult {
    readonly ok: boolean;
    readonly canonicalPath?: string;
    readonly sizeBytes?: number;
    readonly sha256?: string;
    readonly reason?: string;
}

function isContained(rootReal: string, targetReal: string): boolean {
    const a = process.platform === 'win32' ? rootReal.toLowerCase() : rootReal;
    const b = process.platform === 'win32' ? targetReal.toLowerCase() : targetReal;
    const rel = path.relative(a, b);
    return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
}

export function buildBackupArgv(options: { site: string; withFiles: boolean }): string[] {
    const argv = ['--site', options.site.trim(), 'backup'];
    if (options.withFiles) {
        argv.push('--with-files');
    }
    return argv;
}

export function buildRestoreArgv(options: {
    targetSite: string;
    dbBackupPath: string;
    publicFilesPath?: string;
    privateFilesPath?: string;
}): string[] {
    const argv = ['--site', options.targetSite.trim(), 'restore', options.dbBackupPath];
    if (options.publicFilesPath) {
        argv.push('--with-public-files', options.publicFilesPath);
    }
    if (options.privateFilesPath) {
        argv.push('--with-private-files', options.privateFilesPath);
    }
    return argv;
}

export function listSiteBackupArtifacts(benchRoot: string, siteName: string): BackupArtifactEntry[] {
    const siteCheck = validateSiteName(benchRoot, siteName);
    if (!siteCheck.ok || !siteCheck.canonicalSitePath) {
        return [];
    }
    const backupsDir = path.resolve(siteCheck.canonicalSitePath, 'private', 'backups');
    if (!fs.existsSync(backupsDir)) {
        return [];
    }

    let realBackupsDir: string;
    try {
        realBackupsDir = fs.realpathSync(backupsDir);
    } catch {
        return [];
    }

    const entries = fs.readdirSync(realBackupsDir, { withFileTypes: true });
    const files = entries
        .filter((e) => e.isFile())
        .map((e) => e.name)
        .sort()
        .reverse();

    const result: BackupArtifactEntry[] = [];
    for (const fileName of files) {
        const dbMatch = fileName.match(/^(\d{8}_\d{6})-.+-database\.sql(?:\.gz)?$/);
        if (!dbMatch) {
            continue;
        }
        const timestamp = dbMatch[1];
        const dbPath = path.join(realBackupsDir, fileName);
        let dbSizeBytes = 0;
        try {
            dbSizeBytes = fs.statSync(dbPath).size;
        } catch {
            continue;
        }

        const configFile = files.find((f) => f.startsWith(`${timestamp}-`) && f.endsWith('-site_config_backup.json'));
        const publicFile = files.find(
            (f) => f.startsWith(`${timestamp}-`) && f.endsWith('-files.tar') && !f.endsWith('-private-files.tar'),
        );
        const privateFile = files.find((f) => f.startsWith(`${timestamp}-`) && f.endsWith('-private-files.tar'));

        result.push({
            timestamp,
            dbPath,
            dbSizeBytes,
            ...(configFile ? { configBackupPath: path.join(realBackupsDir, configFile) } : {}),
            ...(publicFile ? { publicFilesPath: path.join(realBackupsDir, publicFile) } : {}),
            ...(privateFile ? { privateFilesPath: path.join(realBackupsDir, privateFile) } : {}),
            hasFiles: Boolean(publicFile || privateFile),
        });
    }

    return result;
}

export interface BackupDiskSpaceCheck {
    readonly ok: boolean;
    readonly availableBytes?: number;
    readonly requiredBytes: number;
    readonly reason?: string;
}

export function checkBackupDiskSpace(
    benchRoot: string,
    siteName: string,
    requiredBytes = 64 * 1024 * 1024,
): BackupDiskSpaceCheck {
    const siteCheck = validateSiteName(benchRoot, siteName);
    if (!siteCheck.ok || !siteCheck.canonicalSitePath) {
        return { ok: false, requiredBytes, reason: siteCheck.reason ?? 'Invalid site name.' };
    }
    const backupsDir = path.resolve(siteCheck.canonicalSitePath, 'private', 'backups');
    const probeTarget = fs.existsSync(backupsDir)
        ? backupsDir
        : fs.existsSync(path.resolve(benchRoot, 'sites'))
          ? path.resolve(benchRoot, 'sites')
          : path.resolve(benchRoot);
    if (typeof fs.statfsSync !== 'function') {
        return { ok: true, requiredBytes };
    }
    try {
        const stats = fs.statfsSync(probeTarget);
        const availableBytes = Number(stats.bavail) * Number(stats.bsize);
        if (Number.isFinite(availableBytes) && availableBytes < requiredBytes) {
            return {
                ok: false,
                availableBytes,
                requiredBytes,
                reason: `Insufficient free disk space for backup (${Math.round(availableBytes / (1024 * 1024))} MiB available; at least ${Math.round(requiredBytes / (1024 * 1024))} MiB required).`,
            };
        }
        return { ok: true, availableBytes, requiredBytes };
    } catch {
        return { ok: true, requiredBytes };
    }
}

function sha256FileChunkedSync(filePath: string): string {
    const hash = crypto.createHash('sha256');
    const buf = Buffer.allocUnsafe(64 * 1024);
    const fd = fs.openSync(filePath, 'r');
    try {
        let bytesRead = 0;
        while ((bytesRead = fs.readSync(fd, buf, 0, buf.length, null)) > 0) {
            hash.update(buf.subarray(0, bytesRead));
        }
    } finally {
        fs.closeSync(fd);
    }
    return hash.digest('hex');
}

function sha256FileStreamAsync(filePath: string): Promise<string> {
    return new Promise((resolve, reject) => {
        const hash = crypto.createHash('sha256');
        const stream = fs.createReadStream(filePath, { highWaterMark: 64 * 1024 });
        stream.on('data', (chunk: string | Buffer) => hash.update(chunk));
        stream.on('error', reject);
        stream.on('end', () => resolve(hash.digest('hex')));
    });
}

function resolveContainedBackupArtifact(
    benchRoot: string,
    siteName: string,
    artifactPath: string,
): { ok: true; canonicalPath: string; sizeBytes: number } | { ok: false; reason: string } {
    const siteCheck = validateSiteName(benchRoot, siteName);
    if (!siteCheck.ok || !siteCheck.canonicalSitePath) {
        return { ok: false, reason: siteCheck.reason ?? 'Invalid site name.' };
    }
    const backupsDir = path.resolve(siteCheck.canonicalSitePath, 'private', 'backups');
    let realBackupsDir: string;
    try {
        realBackupsDir = fs.realpathSync(backupsDir);
    } catch {
        return { ok: false, reason: 'Authorized site backups directory does not exist.' };
    }

    let realArtifact: string;
    try {
        realArtifact = fs.realpathSync(artifactPath);
    } catch {
        return { ok: false, reason: 'Backup artifact does not exist or is unreadable.' };
    }

    if (!isContained(realBackupsDir, realArtifact)) {
        return {
            ok: false,
            reason: 'Backup artifact path escapes the authorized site private/backups directory.',
        };
    }

    try {
        const stat = fs.statSync(realArtifact);
        if (!stat.isFile() || stat.size === 0) {
            return { ok: false, reason: 'Backup artifact is empty or not a regular file.' };
        }
        return { ok: true, canonicalPath: realArtifact, sizeBytes: stat.size };
    } catch (error) {
        return {
            ok: false,
            reason: error instanceof Error ? error.message : 'Unable to verify backup artifact.',
        };
    }
}

export function verifyBackupArtifact(
    benchRoot: string,
    siteName: string,
    artifactPath: string,
): BackupVerificationResult {
    const contained = resolveContainedBackupArtifact(benchRoot, siteName, artifactPath);
    if (!contained.ok) {
        return contained;
    }
    try {
        const hash = sha256FileChunkedSync(contained.canonicalPath);
        return {
            ok: true,
            canonicalPath: contained.canonicalPath,
            sizeBytes: contained.sizeBytes,
            sha256: hash,
        };
    } catch (error) {
        return {
            ok: false,
            reason: error instanceof Error ? error.message : 'Unable to verify backup artifact.',
        };
    }
}

export async function verifyBackupArtifactAsync(
    benchRoot: string,
    siteName: string,
    artifactPath: string,
): Promise<BackupVerificationResult> {
    const contained = resolveContainedBackupArtifact(benchRoot, siteName, artifactPath);
    if (!contained.ok) {
        return contained;
    }
    try {
        const hash = await sha256FileStreamAsync(contained.canonicalPath);
        return {
            ok: true,
            canonicalPath: contained.canonicalPath,
            sizeBytes: contained.sizeBytes,
            sha256: hash,
        };
    } catch (error) {
        return {
            ok: false,
            reason: error instanceof Error ? error.message : 'Unable to verify backup artifact.',
        };
    }
}

export function validateClonePlan(plan: { sourceSite: string; targetSite: string; dbBackupPath: string }): {
    ok: boolean;
    reason?: string;
} {
    const src = plan.sourceSite.trim();
    const dst = plan.targetSite.trim();
    if (!src || !dst) {
        return { ok: false, reason: 'Both source and target sites must be specified.' };
    }
    if (src === dst) {
        return { ok: false, reason: 'Target site must be distinct from source site; refusing self-overwrite.' };
    }
    if (!plan.dbBackupPath.trim()) {
        return { ok: false, reason: 'Verified source database backup artifact is required for clone.' };
    }
    return { ok: true };
}
