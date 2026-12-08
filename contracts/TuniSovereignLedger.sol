// SPDX-License-Identifier: MIT
// Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
pragma solidity ^0.8.20;

/// @title TuniSovereignLedger
/// @notice Registre souverain des règlements d'allocation d'eau.
///         On n'inscrit PAS les données brutes des capteurs, seulement un
///         ENGAGEMENT (commitment = hash SHA-256 off-chain) + les métadonnées
///         de décision. Le contrat fait respecter le quota on-chain et empêche
///         le double-ancrage d'un même engagement.
contract TuniSovereignLedger {
    struct Settlement {
        bytes32 commitment;      // engagement ZK (hash des données + décision)
        string governorate;      // gouvernorat concerné
        string threadId;         // identifiant du run de l'agent (traçabilité)
        uint256 allocatedUnits;  // eau allouée (milli-unités, entier)
        uint256 maxQuotaUnits;   // quota max du gouvernorat (milli-unités)
        uint256 timestamp;       // horodatage du bloc
        address recorder;        // qui a ancré
    }

    Settlement[] public settlements;
    mapping(bytes32 => bool) public knownCommitment;

    event SettlementAnchored(
        uint256 indexed id,
        bytes32 indexed commitment,
        string governorate,
        uint256 allocatedUnits,
        uint256 maxQuotaUnits
    );

    error QuotaExceeded(uint256 allocated, uint256 maxQuota);
    error CommitmentAlreadyAnchored(bytes32 commitment);

    /// @notice Ancre un règlement. Rejette si le quota est dépassé ou si
    ///         l'engagement a déjà été inscrit.
    function anchorSettlement(
        bytes32 commitment,
        string calldata governorate,
        string calldata threadId,
        uint256 allocatedUnits,
        uint256 maxQuotaUnits
    ) external returns (uint256 id) {
        if (allocatedUnits > maxQuotaUnits) {
            revert QuotaExceeded(allocatedUnits, maxQuotaUnits);
        }
        if (knownCommitment[commitment]) {
            revert CommitmentAlreadyAnchored(commitment);
        }

        knownCommitment[commitment] = true;
        id = settlements.length;
        settlements.push(
            Settlement(
                commitment,
                governorate,
                threadId,
                allocatedUnits,
                maxQuotaUnits,
                block.timestamp,
                msg.sender
            )
        );

        emit SettlementAnchored(id, commitment, governorate, allocatedUnits, maxQuotaUnits);
    }

    /// @notice Nombre total de règlements ancrés.
    function settlementCount() external view returns (uint256) {
        return settlements.length;
    }

    /// @notice Vérifie qu'un engagement a bien été ancré (preuve d'intégrité).
    function verifyCommitment(bytes32 commitment) external view returns (bool) {
        return knownCommitment[commitment];
    }
}
